
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    CommentForm,
    PostForm,
    RegistrationForm,
    UserUpdateForm,
)
from .models import Category, Comment, Post

User = get_user_model()
POSTS_PER_PAGE = 10


def add_comment_count(posts):
    return posts.annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date', '-id')


def get_published_posts():
    return Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    ).select_related(
        'category', 'location', 'author'
    )


def paginate_posts(request, posts):
    paginator = Paginator(posts, POSTS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    posts = add_comment_count(get_published_posts())
    page_obj = paginate_posts(request, posts)
    return render(
        request,
        'blog/index.html',
        {'page_obj': page_obj},
    )


def post_detail(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related(
            'category', 'location', 'author'
        ),
        id=post_id,
    )

    is_owner = (
        request.user.is_authenticated
        and request.user == post.author
    )

    is_public = (
        post.is_published
        and post.pub_date <= timezone.now()
        and (
            post.category is None
            or post.category.is_published
        )
    )

    if not is_public and not is_owner:
        raise Http404

    comments = post.comments.select_related(
        'author'
    ).order_by('created_at')

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'comments': comments,
            'form': CommentForm(),
        },
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    posts = get_published_posts().filter(category=category)
    posts = add_comment_count(posts)
    page_obj = paginate_posts(request, posts)

    return render(
        request,
        'blog/category.html',
        {
            'category': category,
            'page_obj': page_obj,
        },
    )


def profile(request, username):
    profile_user = get_object_or_404(
        User,
        username=username,
    )

    if request.user == profile_user:
        posts = Post.objects.filter(author=profile_user)
    else:
        posts = get_published_posts().filter(
            author=profile_user
        )

    posts = posts.select_related(
        'category', 'location', 'author'
    )
    posts = add_comment_count(posts)

    page_obj = paginate_posts(request, posts)

    return render(
        request,
        'blog/profile.html',
        {
            'profile': profile_user,
            'page_obj': page_obj,
        },
    )


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blog:index')
    else:
        form = RegistrationForm()

    return render(
        request,
        'registration/registration_form.html',
        {'form': form},
    )


@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            return redirect(
                'blog:profile',
                username=request.user.username,
            )
    else:
        form = PostForm()

    return render(
        request,
        'blog/create.html',
        {'form': form},
    )


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if post.author != request.user:
        return redirect(
            'blog:post_detail',
            post_id=post.id,
        )

    if request.method == 'POST':
        form = PostForm(
            request.POST,
            request.FILES,
            instance=post,
        )

        if form.is_valid():
            form.save()

            return redirect(
                'blog:post_detail',
                post_id=post.id,
            )
    else:
        form = PostForm(instance=post)

    return render(
        request,
        'blog/create.html',
        {
            'form': form,
            'post': post,
        },
    )


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if post.author != request.user:
        raise Http404

    if request.method == 'POST':
        post.delete()

        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    return render(
        request,
        'blog/delete.html',
        {'post': post},
    )


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST':
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()

    return redirect(
        'blog:post_detail',
        post_id=post.id,
    )


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        raise Http404

    if request.method == 'POST':
        form = CommentForm(
            request.POST,
            instance=comment,
        )

        if form.is_valid():
            form.save()

            return redirect(
                'blog:post_detail',
                post_id=post_id,
            )
    else:
        form = CommentForm(instance=comment)

    return render(
        request,
        'blog/comment.html',
        {
            'form': form,
            'comment': comment,
            'post': comment.post,
        },
    )


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        raise Http404

    if request.method == 'POST':
        comment.delete()

        return redirect(
            'blog:post_detail',
            post_id=post_id,
        )

    return render(
        request,
        'blog/delete_comment.html',
        {
            'comment': comment,
            'post': comment.post,
        },
    )


@login_required
def edit_profile(request, username):
    profile_user = get_object_or_404(
        User,
        username=username,
    )

    if request.user != profile_user:
        raise Http404

    if request.method == 'POST':
        form = UserUpdateForm(
            request.POST,
            instance=profile_user,
        )

        if form.is_valid():
            form.save()

            return redirect(
                'blog:profile',
                username=profile_user.username,
            )
    else:
        form = UserUpdateForm(instance=profile_user)

    return render(
        request,
        'blog/edit_profile.html',
        {'form': form},
    )
