from io import BytesIO
from datetime import datetime

import pytest
from blog.forms import ImageFormSet
from activities.models import Activity, TransportCar, TransportWalking
from blog.forms import PostForm
from blog import views as blog_views
from blog.models import GpsCoordinates, Images, Organisation, Post, Videos
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from PIL import Image
from PIL.TiffImagePlugin import IFDRational
# from blogged.blog.forms import PostForm


@pytest.fixture
def authenticated_client(client, django_user_model):
    username = "testuser"
    password = "testpassword"
    django_user_model.objects.create_user(username=username, password=password)
    client.login(username=username, password=password)
    return client


@pytest.fixture
def blog_post():
    post = Post.objects.create(
        title="Sample Blog Post",
        date=datetime.today().date(),
        content="This is a sample blog post for testing.",
        slug="sample-blog-post",
    )
    return post


@pytest.fixture
def post_form_data(blog_post):
    data = {
        "title": blog_post.title,
        "date": blog_post.date,
        "content": blog_post.content,
        "slug": None,
    }
    form = PostForm(data=data)
    yield form


@pytest.mark.django_db
class TestBlogPostCreation:
    def test_blog_post_creation(self, blog_post):
        assert blog_post.title == "Sample Blog Post"
        assert blog_post.content == "This is a sample blog post for testing."
        assert blog_post.date == datetime.today().date()
        # check that auto-generated items are set correctly
        assert blog_post.slug == "sample-blog-post"
        # assert blog_post.created_at == datetime.today() # TODO - how to handle the time difference?
        assert blog_post.id is not None  # should be set after save

    def test_duplicates_do_not_raise_error(self, blog_post):
        # create a second blog post with the same slug
        Post.objects.create(
            title="Sample Blog Post",
            date=datetime.today().date(),
            content="This is a sample blog post for testing.",
            slug="sample-blog-post",
        )

    def test_long_title_slug_truncation(self):
        long_title = "A" * 100  # 100 characters long
        post = Post.objects.create(
            title=long_title,
            date=datetime.today().date(),
            content="Testing long title slug truncation.",
        )
        assert len(post.slug) <= Post.MAX_SLUG_LENGTH
        assert post.slug == "a" * Post.MAX_SLUG_LENGTH


@pytest.mark.django_db
def test_post_form_valid(post_form_data):
    assert post_form_data.is_valid()


@pytest.mark.django_db
def test_upload_post_view(authenticated_client):
    url = reverse("upload-post")

    pot_data = {
        "title": "Test Post",
        "date": "2024-06-01",
        "content": "This is a test post content.",
        # GPS formset data is required even if no gps coordinates are added. TODO - why not the case for images?
        "gps-TOTAL_FORMS": "1",
        "gps-INITIAL_FORMS": "0",
        "gps-MIN_NUM_FORMS": "0",
        "gps-MAX_NUM_FORMS": "1000",
    }

    # submit the post, and expect a redirect on success
    response = authenticated_client.post(url, pot_data)
    assert response.status_code == 302

    # follow the redirect and check that the new post page loads correctly
    final_reponse = authenticated_client.get(response.url, follow=True)
    assert final_reponse.status_code == 200


@pytest.mark.django_db
def test_upload_post_stage_one_creates_draft(authenticated_client):
    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "1",
            "title": "Draft title",
            "date": "2024-06-01",
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    assert "draft=" in response.url

    post = Post.objects.get(title="Draft title")
    assert post.content == ""


@pytest.mark.django_db
def test_upload_post_stage_two_updates_draft(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "2",
            "draft_id": str(draft.pk),
            "content": "Stage two content",
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.content == "Stage two content"


@pytest.mark.django_db
def test_upload_post_stage_two_saves_car_transport_details(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title-transport",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "2",
            "draft_id": str(draft.pk),
            "content": "Stage two content",
            "travel_option": "car",
            "distance": "21.5",
            "carbon_offset": "on",
            "powertrain": "G",
            "passengers": "3",
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    transport = TransportCar.objects.get(activity__post=draft)
    assert transport.distance == 21.5
    assert transport.carbon_offset is True
    assert transport.powertrain == "G"
    assert transport.passengers == 3


@pytest.mark.django_db
def test_upload_post_stage_two_ignores_publish_stage_marker(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title-stage-two-marker",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "2",
            "publish_stage": "3",
            "draft_id": str(draft.pk),
            "content": "Stage two content",
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.content == "Stage two content"


@pytest.mark.django_db
def test_upload_post_stage_three_saves_empty_formsets(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "3",
            "draft_id": str(draft.pk),
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.content == "Stage two content"


@pytest.mark.django_db
def test_upload_post_stage_three_publishes_post(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "3",
            "action": "publish",
            "draft_id": str(draft.pk),
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.status == Post.ArticleStatus.PUBLISHED


@pytest.mark.django_db
def test_upload_post_publish_uses_publish_stage_marker(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title-publish-marker",
    )

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "publish_stage": "3",
            "action": "publish",
            "draft_id": str(draft.pk),
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.status == Post.ArticleStatus.PUBLISHED


@pytest.mark.django_db
def test_extract_gps_coords_handles_ifd_rational_altitude(
    authenticated_client, monkeypatch
):
    monkeypatch.setattr(
        blog_views,
        "get_gps_coordinates_from_meta_data",
        lambda image_path: (55.1234, -3.1234, IFDRational(3, 2)),
    )

    response = authenticated_client.post(
        "/extract-gps-coordinates-script/",
        {
            "image": SimpleUploadedFile(
                "gps.jpg", b"fake-image", content_type="image/jpeg"
            )
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "gps_data_found": True,
        "gps_array": [
            {"lat": 55.1234, "lon": -3.1234, "alt": 1.5, "source_name": "gps.jpg"}
        ],
    }


@pytest.mark.django_db
def test_draft_posts_view_lists_only_drafts(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title",
    )
    published = Post.objects.create(
        title="Published title",
        date=datetime.today().date(),
        content="Published content",
        slug="published-title",
        status=Post.ArticleStatus.PUBLISHED,
    )

    response = authenticated_client.get(reverse("draft_posts"))

    assert response.status_code == 200
    assert draft.title in response.content.decode()
    assert published.title not in response.content.decode()


@pytest.mark.django_db
def test_draft_posts_view_uses_publish_validation_for_resume_stage(
    authenticated_client,
):
    incomplete_stage_one_draft = Post.objects.create(
        title="Incomplete draft",
        date=datetime.today().date(),
        content="Ready content",
        slug="incomplete-draft",
    )
    Post.objects.filter(pk=incomplete_stage_one_draft.pk).update(title="")

    ready_draft = Post.objects.create(
        title="Ready draft",
        date=datetime.today().date(),
        content="Ready to publish",
        slug="ready-draft",
    )

    response = authenticated_client.get(reverse("draft_posts"))

    assert response.status_code == 200
    content = response.content.decode()
    assert f"?draft={incomplete_stage_one_draft.pk}&stage=1" in content
    assert f"publish-draft-{incomplete_stage_one_draft.pk}" not in content
    assert f"?draft={ready_draft.pk}&stage=3" in content
    assert f"publish-draft-{ready_draft.pk}" in content


@pytest.mark.django_db
def test_upload_post_view_hides_stage_one_panel_when_stage_two_is_active(
    authenticated_client,
):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title-stage-two-visible",
    )

    response = authenticated_client.get(
        f"{reverse('upload-post')}?draft={draft.pk}&stage=2"
    )

    assert response.status_code == 200
    assert 'data-stage-panel="1" hidden' in response.content.decode()


@pytest.mark.django_db
def test_publish_post_view_publishes_draft(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Ready to publish",
        slug="draft-title",
    )

    response = authenticated_client.post(reverse("publish_post", args=[draft.pk]))

    assert response.status_code == 302
    draft.refresh_from_db()
    assert draft.status == Post.ArticleStatus.PUBLISHED


@pytest.mark.django_db
def test_publish_post_redirects_to_stage_one_when_post_details_missing(
    authenticated_client,
):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Ready to publish",
        slug="draft-title-missing-details",
    )
    Post.objects.filter(pk=draft.pk).update(title="")

    response = authenticated_client.post(reverse("publish_post", args=[draft.pk]))

    assert response.status_code == 302
    assert response.url == f"{reverse('upload-post')}?draft={draft.pk}&stage=1"
    assert [message.message for message in get_messages(response.wsgi_request)] == [
        "Complete the post details step before publishing."
    ]
    draft.refresh_from_db()
    assert draft.status == Post.ArticleStatus.DRAFT


@pytest.mark.django_db
def test_upload_post_stage_three_publish_redirects_to_stage_one_when_details_missing(
    authenticated_client,
):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title-stage-three-missing-details",
    )
    Post.objects.filter(pk=draft.pk).update(title="")

    response = authenticated_client.post(
        reverse("upload-post"),
        {
            "stage": "3",
            "action": "publish",
            "draft_id": str(draft.pk),
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "gps-MIN_NUM_FORMS": "0",
            "gps-MAX_NUM_FORMS": "1000",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        },
    )

    assert response.status_code == 302
    assert response.url == f"{reverse('upload-post')}?draft={draft.pk}&stage=1"
    assert [message.message for message in get_messages(response.wsgi_request)] == [
        "Complete the post details step before publishing."
    ]
    draft.refresh_from_db()
    assert draft.status == Post.ArticleStatus.DRAFT


def build_test_image_file(name="image.png"):
    image = Image.new("RGB", (1, 1), color="green")
    file_obj = BytesIO()
    image.save(file_obj, format="PNG")
    file_obj.seek(0)
    return SimpleUploadedFile(name, file_obj.read(), content_type="image/png")


@pytest.mark.django_db
def test_image_formset_requires_main_image_when_images_are_present():
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Stage two content",
        slug="draft-title-image-validation",
    )

    formset = ImageFormSet(
        data={
            "images-TOTAL_FORMS": "1",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
            "images-0-caption": "Caption",
        },
        files={"images-0-image": build_test_image_file()},
        instance=draft,
        prefix="images",
    )

    assert not formset.is_valid()
    assert formset.non_form_errors() == [
        "Select at least one main image before saving or publishing."
    ]


@pytest.mark.django_db
def test_delete_draft_view_deletes_draft(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="Ready to delete",
        slug="draft-title-delete",
    )

    response = authenticated_client.post(reverse("delete_draft", args=[draft.pk]))

    assert response.status_code == 302
    assert not Post.objects.filter(pk=draft.pk).exists()


@pytest.mark.django_db
def test_blog_listing_hides_drafts(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title",
    )
    published = Post.objects.create(
        title="Published title",
        date=datetime.today().date(),
        content="Published content",
        slug="published-title",
        status=Post.ArticleStatus.PUBLISHED,
    )

    response = authenticated_client.get(reverse("blog_listing"))

    assert response.status_code == 200
    body = response.content.decode()
    assert body.count('data-testid="post-card"') == 1
    assert published.slug in body
    assert draft.slug not in body


@pytest.mark.django_db
def test_draft_detail_is_not_public(authenticated_client):
    draft = Post.objects.create(
        title="Draft title",
        date=datetime.today().date(),
        content="",
        slug="draft-title",
    )

    response = authenticated_client.get(draft.get_absolute_url())

    assert response.status_code == 404


@pytest.fixture
def staff_client(django_user_model):
    user = django_user_model.objects.create_user(
        username="staff", password="testpassword", is_staff=True
    )
    staff = Client()
    staff.force_login(user)
    return staff


@pytest.fixture
def published_post(db):
    return Post.objects.create(
        title="Published title",
        date="2024-06-01",
        content="Original content",
        status=Post.ArticleStatus.PUBLISHED,
    )


@pytest.mark.django_db
def test_published_editor_requires_staff(authenticated_client, published_post):
    anonymous_client = Client()
    urls = [
        reverse("published_posts"),
        reverse("edit_published_post", args=[published_post.pk]),
    ]
    for url in urls:
        assert anonymous_client.get(url).status_code == 302
        assert authenticated_client.get(url).status_code == 302
        assert (
            authenticated_client.post(
                url, {"stage": "1", "title": "Changed"}
            ).status_code
            == 302
        )
    published_post.refresh_from_db()
    assert published_post.title == "Published title"


@pytest.mark.django_db
def test_published_posts_navigation_and_listing(
    staff_client, authenticated_client, published_post
):
    draft = Post.objects.create(title="Draft title", date="2024-06-01", content="draft")
    response = staff_client.get(reverse("published_posts"))
    assert response.status_code == 200
    assert published_post.title in response.content.decode()
    assert draft.title not in response.content.decode()
    assert (
        reverse("edit_published_post", args=[published_post.pk])
        in response.content.decode()
    )
    assert 'data-testid="nav-published-posts"' in response.content.decode()
    assert (
        'data-testid="nav-published-posts"'
        not in authenticated_client.get(reverse("blog_listing")).content.decode()
    )
    assert (
        staff_client.get(reverse("edit_published_post", args=[draft.pk])).status_code
        == 404
    )
    draft.status = Post.ArticleStatus.ARCHIVED
    draft.save()
    assert (
        staff_client.get(reverse("edit_published_post", args=[draft.pk])).status_code
        == 404
    )


@pytest.mark.django_db
def test_edit_published_post_stages_remain_public(staff_client, published_post):
    org = Organisation.objects.create(name="Restoration group")
    url = reverse("edit_published_post", args=[published_post.pk])
    old_url = published_post.get_absolute_url()
    response = staff_client.get(url)
    assert response.status_code == 200
    assert response.context["stage_one_form"].initial["title"] == "Published title"
    assert response.context["stage_two_form"].initial["content"] == "Original content"
    assert b"Publish post" not in response.content

    response = staff_client.post(
        url,
        {
            "stage": "1",
            "title": "Updated title",
            "date": "2024-06-02",
            "organisation_tags": [org.pk],
            "draft_id": "999999",
        },
    )
    assert response.url == f"{url}?stage=2"
    published_post.refresh_from_db()
    assert published_post.title == "Updated title"
    assert published_post.status == Post.ArticleStatus.PUBLISHED
    assert published_post.get_absolute_url() == old_url
    assert list(published_post.organisation_tags.all()) == [org]

    response = staff_client.post(url, {"stage": "2", "content": "Updated content"})
    assert response.url == f"{url}?stage=3"
    published_post.refresh_from_db()
    assert published_post.content == "Updated content"
    assert published_post.status == Post.ArticleStatus.PUBLISHED
    assert b"Updated content" in staff_client.get(old_url).content

    gps = GpsCoordinates.objects.create(
        post=published_post, latitude=51, longitude=-1, altitude=10
    )
    response = staff_client.post(
        url,
        {
            "stage": "3",
            "gps-TOTAL_FORMS": "1",
            "gps-INITIAL_FORMS": "1",
            "gps-0-id": str(gps.pk),
            "gps-0-latitude": "52",
            "gps-0-longitude": "-1",
            "gps-0-altitude": "10",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "videos-TOTAL_FORMS": "0",
            "videos-INITIAL_FORMS": "0",
        },
    )
    assert response.url == f"{url}?stage=3"
    gps.refresh_from_db()
    assert gps.latitude == 52
    published_post.refresh_from_db()
    assert published_post.status == Post.ArticleStatus.PUBLISHED


@pytest.mark.django_db
def test_edit_published_content_preserves_other_transports(
    staff_client, published_post
):
    first_activity = Activity.objects.create(post=published_post)
    other_activity = Activity.objects.create(post=published_post)
    car = TransportCar.objects.create(
        activity=first_activity, distance=10, powertrain="G", passengers=2
    )
    walking = TransportWalking.objects.create(activity=other_activity, distance=5)

    response = staff_client.post(
        reverse("edit_published_post", args=[published_post.pk]),
        {
            "stage": "2",
            "content": "Updated",
            "travel_option": "car",
            "distance": "10",
            "powertrain": "G",
            "passengers": "2",
        },
    )
    assert response.status_code == 302
    assert TransportWalking.objects.filter(
        pk=walking.pk, activity=other_activity
    ).exists()
    updated_car = TransportCar.objects.get(activity=first_activity)
    assert updated_car.distance == car.distance
    assert updated_car.passengers == car.passengers


@pytest.mark.django_db
def test_edit_published_existing_media(staff_client, published_post, monkeypatch):
    image = Images.objects.create(
        post=published_post,
        image="existing.jpg",
        caption="Old photo",
        is_main_image=True,
    )
    video = Videos.objects.create(
        post=published_post, video="existing.mp4", caption="Old video"
    )
    monkeypatch.setattr(image.image.storage, "url", lambda name: f"/media/{name}")
    url = reverse("edit_published_post", args=[published_post.pk])
    response = staff_client.get(f"{url}?stage=3")
    assert response.status_code == 200
    assert b"Old photo" in response.content
    assert b"Old video" in response.content

    response = staff_client.post(
        url,
        {
            "stage": "3",
            "gps-TOTAL_FORMS": "0",
            "gps-INITIAL_FORMS": "0",
            "images-TOTAL_FORMS": "1",
            "images-INITIAL_FORMS": "1",
            "images-0-id": str(image.pk),
            "images-0-caption": "New photo",
            "images-0-is_main_image": "on",
            "videos-TOTAL_FORMS": "1",
            "videos-INITIAL_FORMS": "1",
            "videos-0-id": str(video.pk),
            "videos-0-caption": "New video",
        },
    )
    assert response.status_code == 302
    image.refresh_from_db()
    video.refresh_from_db()
    assert image.caption == "New photo"
    assert image.image.name == "existing.jpg"
    assert video.caption == "New video"
    assert video.video.name == "existing.mp4"


@pytest.mark.django_db
def test_edit_published_invalid_submission_preserves_post(staff_client, published_post):
    url = reverse("edit_published_post", args=[published_post.pk])
    response = staff_client.post(url, {"stage": "1", "title": "", "date": "2024-06-01"})
    assert response.status_code == 200
    assert b"This field is required" in response.content
    published_post.refresh_from_db()
    assert published_post.title == "Published title"
    assert published_post.status == Post.ArticleStatus.PUBLISHED

    response = staff_client.post(url, {"stage": "3"})
    assert response.status_code == 200
    assert b"ManagementForm data is missing" in response.content
    assert staff_client.post(url, {"stage": "invalid"}).status_code == 404
