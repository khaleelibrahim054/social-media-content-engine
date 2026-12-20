from reels.constants.permissions import Permission
from reels.container import Container
from reels.dtos.role import RoleWriteDto
from reels.dtos.user import UserCreateDto, UserUpdateDto
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus
from reels.result import Err, Ok
from tests.support.factories import actor_with, full_actor, make_user


async def test_system_roles_are_seeded_once_and_owner_stores_no_permission_rows(container: Container) -> None:
    await container.role_service().ensure_system_roles()  # second call: idempotent
    roles = {r.system_key: r for r in await container.role_service().list_roles()}
    assert set(roles) == {RoleKey.OWNER, RoleKey.REVIEWER}
    assert (
        roles[RoleKey.OWNER].permissions == []
    )  # all permissions come from the rule, so new ones apply automatically
    assert sorted(roles[RoleKey.REVIEWER].permissions) == sorted(
        ["pages:view", "reels:view", "reels:approve", "reels:comment", "metrics:view"]
    )


async def test_owner_gets_every_permission_when_signing_in(container: Container) -> None:
    await make_user(container)
    login = await container.auth_service().login("owner@example.test", "correct horse battery", None, None)
    assert isinstance(login, Ok)
    assert login.value.me.permissions == sorted(p.value for p in Permission)


async def test_create_user_rules(container: Container) -> None:
    admin = await make_user(container)
    service = container.user_service()
    assert await service.create(actor_with(admin), UserCreateDto(email="a@b.co", name="A")) == Err(
        "auth.forbidden"
    )
    assert await service.create(full_actor(admin), UserCreateDto(email="bad", name="A")) == Err(
        "users.email_invalid"
    )
    ok = await service.create(full_actor(admin), UserCreateDto(email="a@b.co", name="A"))
    assert isinstance(ok, Ok)
    assert await service.create(full_actor(admin), UserCreateDto(email="A@B.co", name="A")) == Err(
        "users.email_exists"
    )


async def test_the_last_active_owner_cannot_be_disabled_or_demoted(container: Container) -> None:
    owner = await make_user(container)
    service = container.user_service()
    actor = full_actor(owner)
    assert await service.disable(actor, owner.id, None) == Err("users.last_owner")
    assert await service.update(actor, owner.id, UserUpdateDto(role_ids=[])) == Err("users.last_owner")
    second = await make_user(container, "second@example.test")
    assert isinstance(await service.disable(actor, second.id, None), Ok)  # another owner remains


async def test_disable_enable_cycle(container: Container) -> None:
    admin = await make_user(container)
    user = await make_user(container, "r@example.test", role=RoleKey.REVIEWER)
    service = container.user_service()
    disabled = await service.disable(full_actor(admin), user.id, "left")
    assert isinstance(disabled, Ok) and disabled.value.status is UserStatus.DISABLED
    assert await service.disable(full_actor(admin), user.id, None) == Err("users.already_disabled")
    enabled = await service.enable(full_actor(admin), user.id)
    assert isinstance(enabled, Ok) and enabled.value.status is UserStatus.ACTIVE
    assert await service.enable(full_actor(admin), user.id) == Err("users.not_disabled")


async def test_role_crud_and_guards(container: Container) -> None:
    admin = await make_user(container)
    roles = container.role_service()
    actor = full_actor(admin)
    created = await roles.create(actor, RoleWriteDto(name="Editors", permissions=["reels:view"]))
    assert isinstance(created, Ok)
    assert await roles.create(actor, RoleWriteDto(name="editors")) == Err("roles.name_exists")
    assert await roles.create(actor, RoleWriteDto(name="X", permissions=["nope:nope"])) == Err(
        "roles.unknown_permission"
    )
    assert await roles.create(actor_with(admin), RoleWriteDto(name="Y")) == Err("auth.forbidden")

    users = container.user_service()
    member = await make_user(container, "e@example.test", role=None, role_ids=[created.value.id])
    assert await roles.delete(actor, created.value.id) == Err("roles.in_use")
    assert isinstance(await users.update(actor, member.id, UserUpdateDto(role_ids=[])), Ok)
    assert isinstance(await roles.delete(actor, created.value.id), Ok)
    assert await roles.get_role(created.value.id) is None


async def test_system_roles_are_protected(container: Container) -> None:
    admin = await make_user(container)
    roles = container.role_service()
    actor = full_actor(admin)
    by_key = {r.system_key: r for r in await roles.list_roles()}
    owner, reviewer = by_key[RoleKey.OWNER], by_key[RoleKey.REVIEWER]
    assert await roles.delete(actor, owner.id) == Err("roles.system_locked")
    assert await roles.update(actor, owner.id, RoleWriteDto(name="Owner", permissions=[])) == Err(
        "roles.system_locked"
    )
    assert await roles.update(actor, reviewer.id, RoleWriteDto(name="Renamed")) == Err("roles.system_locked")
    assert isinstance(
        await roles.update(actor, reviewer.id, RoleWriteDto(name="Reviewer", permissions=["reels:view"])), Ok
    )


async def test_only_an_owner_can_hand_out_the_owner_role(container: Container) -> None:
    owner = await make_user(container)
    manager = await make_user(container, "m@example.test", role=None)
    owner_role = next(r for r in await container.role_service().list_roles() if r.system_key is RoleKey.OWNER)
    service = container.user_service()
    weak = actor_with(manager, Permission.USERS_MANAGE)
    assert await service.create(
        weak, UserCreateDto(email="x@example.test", name="X", role_ids=[owner_role.id])
    ) == Err("auth.forbidden")
    assert await service.update(weak, manager.id, UserUpdateDto(role_ids=[owner_role.id])) == Err(
        "auth.forbidden"
    )
    ok = await service.create(
        full_actor(owner), UserCreateDto(email="x@example.test", name="X", role_ids=[owner_role.id])
    )
    assert isinstance(ok, Ok)


async def test_users_manage_alone_cannot_reach_an_owner_account(container: Container) -> None:
    owner = await make_user(container)
    helper = await make_user(container, "helper@example.test", role=RoleKey.REVIEWER)
    actor = actor_with(helper, Permission.USERS_MANAGE)
    service = container.user_service()
    assert await service.issue_reset_link(actor, owner.id) == Err("auth.forbidden")
    assert await service.disable(actor, owner.id, None) == Err("auth.forbidden")
    assert await service.enable(actor, owner.id) == Err("auth.forbidden")
    assert await service.update(actor, owner.id, UserUpdateDto(name="Hijacked")) == Err("auth.forbidden")
    assert isinstance(
        await service.issue_reset_link(full_actor(owner), helper.id), Ok
    )  # Owners can still manage others
