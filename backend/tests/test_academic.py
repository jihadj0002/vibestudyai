import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from academic.models import (
    AcademicProgram,
    Course,
    CourseOffering,
    CourseTopic,
    Department,
    Faculty,
    Semester,
    TopicPrerequisite,
    University,
)
from accounts.models import User
from core.models import OwnershipQuerySet

pytestmark = pytest.mark.django_db(transaction=True)

COURSES_URL = reverse("academic-courses")
CATALOGUE_URL = reverse("academic-catalogue")
LINKS_URL = reverse("academic-topic-links")


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user_a():
    return User.objects.create_user(email="alice@test.com", username="alice", password="pass1234")


@pytest.fixture
def user_b():
    return User.objects.create_user(email="bob@test.com", username="bob", password="pass1234")


def _create_course(client, name="Numerical Methods", **extra):
    resp = client.post(COURSES_URL, {"name": name, **extra}, format="json")
    assert resp.status_code == 201, resp.data
    return resp.data


def _create_topic(client, course_id, title, parent=None, position=0):
    payload = {"title": title, "position": position}
    if parent is not None:
        payload["parent"] = parent
    url = reverse("academic-course-topics", kwargs={"pk": course_id})
    resp = client.post(url, payload, format="json")
    assert resp.status_code == 201, resp.data
    return resp.data


def _make_catalogue_course(name="Numerical Methods", code="CSE401"):
    uni = University.objects.create(name="AIUB", code="AIUB")
    dept = Department.objects.create(university=uni, name="Computer Science", code="CSE")
    program = AcademicProgram.objects.create(department=dept, name="BSc CSE", code="BCSE")
    semester = Semester.objects.create(academic_program=program, number=4, label="Semester 4")
    faculty = Faculty.objects.create(name="Dr. Rahman", department=dept)
    course = Course.objects.create(
        is_catalogue=True,
        owner=None,
        name=name,
        code=code,
        university=uni,
        department=dept,
        academic_program=program,
        semester=semester,
        faculty=faculty,
        credit_hours=3,
    )
    offering = CourseOffering.objects.create(
        course=course,
        semester=semester,
        academic_year="2026",
        section="A",
        faculty=faculty,
    )
    return course, offering


def _numerical_methods_tree(client, course_id):
    ids = {}
    roots = [
        ("01. Introduction", 1),
        ("02. Error Analysis", 2),
        ("03. Root Finding Methods", 3),
        ("04. Interpolation", 4),
        ("05. Numerical Integration", 5),
        ("06. Linear Systems", 6),
    ]
    for title, pos in roots:
        ids[title] = _create_topic(client, course_id, title, position=pos)["id"]
    children = {
        "03. Root Finding Methods": [
            ("Bisection Method", 1),
            ("False Position Method", 2),
            ("Newton-Raphson Method", 3),
        ],
        "04. Interpolation": [
            ("Lagrange Interpolation", 1),
            ("Newton Interpolation", 2),
        ],
        "06. Linear Systems": [
            ("Gaussian Elimination", 1),
            ("Gauss-Seidel Method", 2),
        ],
    }
    for parent_title, items in children.items():
        for title, pos in items:
            topic = _create_topic(
                client,
                course_id,
                title,
                parent=ids[parent_title],
                position=pos,
            )
            ids[title] = topic["id"]
    return ids


# ---------------------------------------------------------------------------
# Ownership base
# ---------------------------------------------------------------------------


def test_ownership_queryset_scopes_to_user(user_a, user_b):
    Course.objects.create(owner=user_a, name="Alice Course")
    Course.objects.create(owner=user_b, name="Bob Course")
    Course.objects.create(is_catalogue=True, owner=None, name="Catalogue Course")

    assert list(Course.objects.for_user(user_a).values_list("name", flat=True)) == ["Alice Course"]
    assert list(Course.objects.for_user(AnonymousUser())) == []
    assert set(Course.objects.visible_to(user_a).values_list("name", flat=True)) == {
        "Alice Course",
        "Catalogue Course",
    }
    assert list(OwnershipQuerySet(model=Course).for_user(AnonymousUser())) == []


def test_topic_queryset_owner_field_path(user_a, user_b):
    course_a = Course.objects.create(owner=user_a, name="A")
    course_b = Course.objects.create(owner=user_b, name="B")
    CourseTopic.objects.create(course=course_a, title="A topic")
    CourseTopic.objects.create(course=course_b, title="B topic")
    assert list(CourseTopic.objects.for_user(user_a).values_list("title", flat=True)) == ["A topic"]
    assert list(CourseTopic.objects.for_user(AnonymousUser())) == []


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------


def test_course_create_and_list_is_owner_scoped(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client)
    assert course["owner"] == user_a.id
    assert course["is_catalogue"] is False
    assert client.get(COURSES_URL).data[0]["name"] == "Numerical Methods"

    client.force_login(user_b)
    assert client.get(COURSES_URL).data == []
    detail_url = reverse("academic-course-detail", kwargs={"pk": course["id"]})
    assert client.get(detail_url).status_code == 404


def test_course_requires_name(client, user_a):
    client.force_login(user_a)
    resp = client.post(COURSES_URL, {"code": "CSE401"}, format="json")
    assert resp.status_code == 400
    assert "name" in resp.data


def test_course_without_university_or_offering_is_allowed(client, user_a):
    client.force_login(user_a)
    course = _create_course(client, name="Self Study: Numerical Methods")
    assert course["offering"] is None
    assert course["university"] is None


def test_personal_course_can_link_offering_and_inherits_context(client, user_a):
    client.force_login(user_a)
    catalogue_course, offering = _make_catalogue_course()
    course = _create_course(client, name="My Numerical Methods", offering=offering.id)
    assert course["offering"] == offering.id
    assert course["code"] == catalogue_course.code
    assert course["university"] == catalogue_course.university_id
    assert course["department"] == catalogue_course.department_id
    assert course["academic_program"] == catalogue_course.academic_program_id
    assert course["semester"] == offering.semester_id
    assert course["faculty"] == offering.faculty_id


def test_offering_on_personal_course_is_rejected(client, user_a):
    client.force_login(user_a)
    personal = Course.objects.create(owner=user_a, name="Personal")
    offering = CourseOffering.objects.create(course=personal, section="A")
    resp = client.post(
        COURSES_URL,
        {"name": "Another", "offering": offering.id},
        format="json",
    )
    assert resp.status_code == 400


def test_course_update_and_delete_owner_only(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client)
    detail_url = reverse("academic-course-detail", kwargs={"pk": course["id"]})

    client.force_login(user_b)
    assert client.patch(detail_url, {"name": "Hacked"}, format="json").status_code == 404
    assert client.delete(detail_url).status_code == 404

    client.force_login(user_a)
    resp = client.patch(detail_url, {"description": "Root finding"}, format="json")
    assert resp.status_code == 200
    assert resp.data["description"] == "Root finding"
    assert client.delete(detail_url).status_code == 204
    assert client.get(detail_url).status_code == 404


def test_unauthenticated_academic_requests_are_rejected(client):
    assert client.get(COURSES_URL).status_code in (401, 403)
    assert client.get(CATALOGUE_URL).status_code in (401, 403)


# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------


def test_catalogue_list_search_select_and_unselect(client, user_a):
    client.force_login(user_a)
    catalogue_course, _ = _make_catalogue_course()

    listing = client.get(CATALOGUE_URL).data
    assert len(listing) == 1
    assert listing[0]["is_catalogue"] is True
    assert listing[0]["is_selected"] is False

    assert len(client.get(CATALOGUE_URL, {"q": "Numerical"}).data) == 1
    assert client.get(CATALOGUE_URL, {"q": "Quantum"}).data == []

    select_url = reverse("academic-catalogue-select", kwargs={"pk": catalogue_course.id})
    resp = client.post(select_url)
    assert resp.status_code == 200
    assert resp.data["is_selected"] is True
    assert [c["id"] for c in client.get(COURSES_URL).data] == [catalogue_course.id]
    assert client.get(CATALOGUE_URL).data[0]["is_selected"] is True

    detail_url = reverse("academic-course-detail", kwargs={"pk": catalogue_course.id})
    assert client.get(detail_url).status_code == 200
    assert client.patch(detail_url, {"name": "Hacked"}, format="json").status_code == 403
    assert client.delete(detail_url).status_code == 403

    resp = client.delete(select_url)
    assert resp.status_code == 200
    assert resp.data["is_selected"] is False
    assert client.get(COURSES_URL).data == []

    personal = _create_course(client, name="Personal")
    bad_select = reverse("academic-catalogue-select", kwargs={"pk": personal["id"]})
    assert client.post(bad_select).status_code == 404


def test_duplicate_catalogue_course_creates_private_copy(client, user_a, user_b):
    client.force_login(user_a)
    catalogue_course, _ = _make_catalogue_course()
    CourseTopic.objects.create(course=catalogue_course, title="01. Introduction")
    resp = client.post(reverse("academic-course-duplicate", kwargs={"pk": catalogue_course.id}))
    assert resp.status_code == 201
    assert resp.data["is_catalogue"] is False
    assert resp.data["owner"] == user_a.id
    assert resp.data["topics_cloned"] == 1

    client.force_login(user_b)
    assert client.get(COURSES_URL).data == []


# ---------------------------------------------------------------------------
# Topic tree (gate: Numerical Methods)
# ---------------------------------------------------------------------------


def test_numerical_methods_topic_tree_from_srs_and_isolation(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client)
    ids = _numerical_methods_tree(client, course["id"])

    rows = client.get(reverse("academic-course-topics", kwargs={"pk": course["id"]})).data
    assert len(rows) == 13
    by_title = {row["title"]: row for row in rows}
    assert by_title["01. Introduction"]["parent"] is None
    assert by_title["03. Root Finding Methods"]["parent"] is None
    assert by_title["Bisection Method"]["parent"] == ids["03. Root Finding Methods"]
    assert by_title["Newton-Raphson Method"]["parent"] == ids["03. Root Finding Methods"]
    assert by_title["Lagrange Interpolation"]["parent"] == ids["04. Interpolation"]
    assert by_title["Gauss-Seidel Method"]["parent"] == ids["06. Linear Systems"]
    assert by_title["05. Numerical Integration"]["parent"] is None

    detail = client.get(reverse("academic-course-detail", kwargs={"pk": course["id"]})).data
    assert len(detail["topics"]) == 13
    assert detail["progress"]["total"] == 13
    assert detail["progress"]["studied"] == 0

    # Gate: a second user cannot see the course or any of its topics.
    client.force_login(user_b)
    assert client.get(COURSES_URL).data == []
    course_url = reverse("academic-course-detail", kwargs={"pk": course["id"]})
    topics_url = reverse("academic-course-topics", kwargs={"pk": course["id"]})
    assert client.get(course_url).status_code == 404
    assert client.get(topics_url).status_code == 404
    first_topic_url = reverse("academic-topic-detail", kwargs={"pk": ids["01. Introduction"]})
    assert client.get(first_topic_url).status_code == 404
    assert client.patch(first_topic_url, {"title": "Hacked"}, format="json").status_code == 404
    assert client.post(topics_url, {"title": "Injected"}, format="json").status_code == 404


def test_topic_parent_validation(client, user_a):
    client.force_login(user_a)
    course = _create_course(client, name="Course 1")
    other_course = _create_course(client, name="Course 2")
    root = _create_topic(client, course["id"], "Root")
    child = _create_topic(client, course["id"], "Child", parent=root["id"])
    foreign = _create_topic(client, other_course["id"], "Foreign")
    topics_url = reverse("academic-course-topics", kwargs={"pk": course["id"]})
    root_url = reverse("academic-topic-detail", kwargs={"pk": root["id"]})

    bad_parent = client.post(topics_url, {"title": "Bad", "parent": foreign["id"]}, format="json")
    assert bad_parent.status_code == 400

    cycle = client.patch(root_url, {"parent": child["id"]}, format="json")
    assert cycle.status_code == 400
    self_parent = client.patch(root_url, {"parent": root["id"]}, format="json")
    assert self_parent.status_code == 400
    grandchild = _create_topic(client, course["id"], "Grandchild", parent=child["id"])
    cycle2 = client.patch(root_url, {"parent": grandchild["id"]}, format="json")
    assert cycle2.status_code == 400


def test_topic_update_and_delete_cascade(client, user_a):
    client.force_login(user_a)
    course = _create_course(client)
    root = _create_topic(client, course["id"], "Root")
    child = _create_topic(client, course["id"], "Child", parent=root["id"])
    child_url = reverse("academic-topic-detail", kwargs={"pk": child["id"]})
    resp = client.patch(child_url, {"title": "Renamed"}, format="json")
    assert resp.status_code == 200
    assert resp.data["title"] == "Renamed"

    root_url = reverse("academic-topic-detail", kwargs={"pk": root["id"]})
    assert client.delete(root_url).status_code == 204
    assert CourseTopic.objects.filter(course_id=course["id"]).count() == 0


# ---------------------------------------------------------------------------
# Prerequisites
# ---------------------------------------------------------------------------


def test_prerequisites_rules_and_cycles(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client, name="Course A")
    other_course = _create_course(client, name="Course B")
    t1 = _create_topic(client, course["id"], "T1")
    t2 = _create_topic(client, course["id"], "T2")
    t3 = _create_topic(client, course["id"], "T3")
    t_other = _create_topic(client, other_course["id"], "Other")
    url_t2 = reverse("academic-topic-prerequisites", kwargs={"pk": t2["id"]})
    url_t3 = reverse("academic-topic-prerequisites", kwargs={"pk": t3["id"]})
    url_t1 = reverse("academic-topic-prerequisites", kwargs={"pk": t1["id"]})

    assert client.post(url_t2, {"prerequisite": t2["id"]}, format="json").status_code == 400
    assert client.post(url_t2, {"prerequisite": t_other["id"]}, format="json").status_code == 400
    first = client.post(url_t2, {"prerequisite": t1["id"]}, format="json")
    assert first.status_code == 201
    duplicate = client.post(url_t2, {"prerequisite": t1["id"]}, format="json")
    assert duplicate.status_code == 400

    assert client.post(url_t3, {"prerequisite": t2["id"]}, format="json").status_code == 201
    cycle = client.post(url_t1, {"prerequisite": t3["id"]}, format="json")
    assert cycle.status_code == 400

    listing = client.get(url_t2).data
    assert len(listing) == 1
    delete_url = reverse(
        "academic-topic-prerequisite-delete",
        kwargs={"pk": t2["id"], "prereq_pk": first.data["id"]},
    )

    client.force_login(user_b)
    assert client.post(url_t2, {"prerequisite": t1["id"]}, format="json").status_code == 404
    assert client.delete(delete_url).status_code == 404

    client.force_login(user_a)
    assert client.delete(delete_url).status_code == 204
    assert TopicPrerequisite.objects.filter(topic_id=t2["id"]).count() == 0


# ---------------------------------------------------------------------------
# Cross-course topic links
# ---------------------------------------------------------------------------


def test_cross_course_topic_links(client, user_a, user_b):
    client.force_login(user_a)
    course_a = _create_course(client, name="Course A")
    course_b = _create_course(client, name="Course B")
    topic_a = _create_topic(client, course_a["id"], "Matrix Operations")
    topic_a2 = _create_topic(client, course_a["id"], "Vector Spaces")
    topic_b = _create_topic(client, course_b["id"], "Linear Algebra")

    payload = {"from_topic": topic_a["id"], "to_topic": topic_b["id"], "note": "foundation"}
    resp = client.post(LINKS_URL, payload, format="json")
    assert resp.status_code == 201
    assert resp.data["owner"] == user_a.id
    link_id = resp.data["id"]

    assert client.post(LINKS_URL, payload, format="json").status_code == 400
    same_course = {"from_topic": topic_a["id"], "to_topic": topic_a2["id"]}
    assert client.post(LINKS_URL, same_course, format="json").status_code == 400
    self_link = {"from_topic": topic_a["id"], "to_topic": topic_a["id"]}
    assert client.post(LINKS_URL, self_link, format="json").status_code == 400
    assert len(client.get(LINKS_URL).data) == 1

    client.force_login(user_b)
    assert client.get(LINKS_URL).data == []
    link_url = reverse("academic-topic-link-detail", kwargs={"pk": link_id})
    assert client.delete(link_url).status_code == 404
    foreign_payload = {"from_topic": topic_a["id"], "to_topic": topic_a2["id"]}
    assert client.post(LINKS_URL, foreign_payload, format="json").status_code == 400

    client.force_login(user_a)
    assert client.delete(link_url).status_code == 204
    assert client.get(LINKS_URL).data == []


# ---------------------------------------------------------------------------
# Progress: per-student status, history, undo
# ---------------------------------------------------------------------------


def test_topic_progress_history_and_undo(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client)
    topic = _create_topic(client, course["id"], "Newton-Raphson Method")
    progress_url = reverse("academic-topic-progress", kwargs={"pk": topic["id"]})
    undo_url = reverse("academic-topic-progress-undo", kwargs={"pk": topic["id"]})

    initial = client.get(progress_url).data
    assert initial["status"] == "not_started"
    assert initial["history"] == []

    resp = client.post(
        progress_url,
        {"status": "learning", "confidence": 40, "note": "Started reading"},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["status"] == "learning"
    assert resp.data["confidence"] == 40
    assert resp.data["updated_by"] == "student"
    assert len(resp.data["history"]) == 1
    assert resp.data["history"][0]["from_status"] == ""
    assert resp.data["history"][0]["to_status"] == "learning"

    same = client.post(progress_url, {"status": "learning"}, format="json")
    assert same.status_code == 200
    assert len(same.data["history"]) == 1

    understood = client.post(
        progress_url, {"status": "understood", "confidence": 85}, format="json"
    )
    assert understood.data["status"] == "understood"
    assert len(understood.data["history"]) == 2
    assert understood.data["history"][0]["to_status"] == "understood"
    assert understood.data["history"][0]["from_status"] == "learning"

    undone = client.post(undo_url)
    assert undone.status_code == 200
    assert undone.data["status"] == "learning"
    assert len(undone.data["history"]) == 3
    assert undone.data["history"][0]["note"] == "Undo"

    bad = client.post(progress_url, {"status": "bogus"}, format="json")
    assert bad.status_code == 400

    summary = client.get(reverse("academic-course-detail", kwargs={"pk": course["id"]})).data[
        "progress"
    ]
    assert summary["total"] == 1
    assert summary["studied"] == 1
    assert summary["percent"] == 100

    client.force_login(user_b)
    assert client.get(progress_url).status_code == 404
    assert client.post(progress_url, {"status": "completed"}, format="json").status_code == 404


def test_progress_is_isolated_per_student_on_catalogue_course(client, user_a, user_b):
    catalogue_course, _ = _make_catalogue_course()
    topic = CourseTopic.objects.create(course=catalogue_course, title="01. Introduction")
    progress_url = reverse("academic-topic-progress", kwargs={"pk": topic.id})

    client.force_login(user_a)
    assert client.post(progress_url, {"status": "understood"}, format="json").status_code == 200

    client.force_login(user_b)
    assert client.get(progress_url).data["status"] == "not_started"
    assert client.post(progress_url, {"status": "learning"}, format="json").status_code == 200
    assert client.get(progress_url).data["status"] == "learning"

    client.force_login(user_a)
    assert client.get(progress_url).data["status"] == "understood"


def test_progress_allowed_on_catalogue_topic(client, user_a):
    # Progress is always allowed on a visible topic, even for catalogue topics.
    catalogue_course, _ = _make_catalogue_course()
    topic = CourseTopic.objects.create(course=catalogue_course, title="01. Introduction")
    client.force_login(user_a)
    url = reverse("academic-topic-progress", kwargs={"pk": topic.id})
    assert client.post(url, {"status": "practicing"}, format="json").status_code == 200


# ---------------------------------------------------------------------------
# Duplication
# ---------------------------------------------------------------------------


def test_duplicate_course_clones_tree_prerequisites_and_is_private(client, user_a, user_b):
    client.force_login(user_a)
    course = _create_course(client, name="Numerical Methods", code="CSE401")
    ids = _numerical_methods_tree(client, course["id"])
    prereq_url = reverse(
        "academic-topic-prerequisites", kwargs={"pk": ids["Newton-Raphson Method"]}
    )
    assert (
        client.post(
            prereq_url, {"prerequisite": ids["False Position Method"]}, format="json"
        ).status_code
        == 201
    )

    duplicate_url = reverse("academic-course-duplicate", kwargs={"pk": course["id"]})
    resp = client.post(duplicate_url, {"name": "Numerical Methods 2026"}, format="json")
    assert resp.status_code == 201
    copy_data = resp.data
    assert copy_data["id"] != course["id"]
    assert copy_data["name"] == "Numerical Methods 2026"
    assert copy_data["owner"] == user_a.id
    assert copy_data["is_catalogue"] is False
    assert copy_data["topics_cloned"] == 13

    copy_rows = client.get(reverse("academic-course-topics", kwargs={"pk": copy_data["id"]})).data
    original_rows = client.get(reverse("academic-course-topics", kwargs={"pk": course["id"]})).data
    assert len(copy_rows) == 13
    copy_by_title = {row["title"]: row for row in copy_rows}
    assert (
        copy_by_title["Newton-Raphson Method"]["parent"]
        == copy_by_title["03. Root Finding Methods"]["id"]
    )
    assert copy_by_title["Newton-Raphson Method"]["prerequisites"] == [
        copy_by_title["False Position Method"]["id"]
    ]
    # Original untouched.
    original_by_title = {row["title"]: row for row in original_rows}
    assert original_by_title["Newton-Raphson Method"]["id"] == ids["Newton-Raphson Method"]
    assert TopicPrerequisite.objects.filter(topic__course_id=course["id"]).count() == 1
    assert TopicPrerequisite.objects.filter(topic__course_id=copy_data["id"]).count() == 1

    client.force_login(user_b)
    assert (
        client.get(reverse("academic-course-detail", kwargs={"pk": copy_data["id"]})).status_code
        == 404
    )
    assert client.post(duplicate_url).status_code == 404
