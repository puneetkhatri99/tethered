from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.features.pairing.exceptions import (
    CannotJoinOwnCodeException,
    CurrentUserAlreadyPairedException,
    PairCodeRequiredException,
    PairingCodeNotFoundException,
    TargetUserAlreadyPairedException,
)
from app.features.pairing.service import PairingService


@pytest.mark.asyncio
async def test_get_current_pairing_code_returns_user_pairing_state():
    pair_id = uuid4()
    user = SimpleNamespace(pairing_token="A8K92L", paired=True, active_partnership_id=pair_id)

    service = PairingService.__new__(PairingService)

    result = await service.get_current_pairing_code(user)

    assert result.pairing_code == "A8K92L"
    assert result.paired is True
    assert result.pair_id == pair_id


@pytest.mark.asyncio
async def test_join_pairing_code_creates_pair_and_updates_users():
    current_user = SimpleNamespace(
        id=uuid4(),
        pairing_token="B7M35X",
        paired=False,
        active_partnership_id=None,
    )
    target_user = SimpleNamespace(
        id=uuid4(),
        pairing_token="A8K92L",
        paired=False,
        active_partnership_id=None,
    )
    pair = SimpleNamespace(id=uuid4())
    db = _FakeDb()
    repository = _FakeRepository(current_user=current_user, target_user=target_user, pair=pair)
    service = _service(db=db, repository=repository)

    result = await service.join_pairing_code(current_user=current_user, code=" a8k92l ")

    assert result == pair
    assert repository.requested_code == "A8K92L"
    assert repository.created_with == (target_user, current_user)
    assert current_user.paired is True
    assert target_user.paired is True
    assert current_user.active_partnership_id == pair.id
    assert target_user.active_partnership_id == pair.id
    assert db.commits == 1
    assert db.refreshed == [pair]


@pytest.mark.asyncio
async def test_join_pairing_code_rejects_empty_code():
    service = _service()

    with pytest.raises(PairCodeRequiredException):
        await service.join_pairing_code(current_user=SimpleNamespace(id=uuid4()), code="   ")


@pytest.mark.asyncio
async def test_join_pairing_code_rejects_already_paired_current_user():
    current_user = SimpleNamespace(id=uuid4(), paired=True)
    service = _service(repository=_FakeRepository(current_user=current_user))

    with pytest.raises(CurrentUserAlreadyPairedException):
        await service.join_pairing_code(current_user=current_user, code="A8K92L")


@pytest.mark.asyncio
async def test_join_pairing_code_rejects_invalid_code():
    current_user = SimpleNamespace(id=uuid4(), paired=False)
    service = _service(repository=_FakeRepository(current_user=current_user, target_user=None))

    with pytest.raises(PairingCodeNotFoundException):
        await service.join_pairing_code(current_user=current_user, code="A8K92L")


@pytest.mark.asyncio
async def test_join_pairing_code_rejects_own_code():
    user = SimpleNamespace(id=uuid4(), paired=False)
    service = _service(repository=_FakeRepository(current_user=user, target_user=user))

    with pytest.raises(CannotJoinOwnCodeException):
        await service.join_pairing_code(current_user=user, code="A8K92L")


@pytest.mark.asyncio
async def test_join_pairing_code_rejects_already_paired_target_user():
    current_user = SimpleNamespace(id=uuid4(), paired=False)
    target_user = SimpleNamespace(id=uuid4(), paired=True)
    service = _service(repository=_FakeRepository(current_user=current_user, target_user=target_user))

    with pytest.raises(TargetUserAlreadyPairedException):
        await service.join_pairing_code(current_user=current_user, code="A8K92L")


def _service(db=None, repository=None):
    service = PairingService.__new__(PairingService)
    service.db = db or _FakeDb()
    service.repository = repository or _FakeRepository()
    return service


class _FakeDb:
    def __init__(self):
        self.commits = 0
        self.refreshed = []

    async def commit(self):
        self.commits += 1

    async def refresh(self, model):
        self.refreshed.append(model)


class _FakeRepository:
    def __init__(self, *, current_user=None, target_user=None, pair=None):
        self.current_user = current_user
        self.target_user = target_user
        self.pair = pair or SimpleNamespace(id=uuid4())
        self.requested_code = None
        self.created_with = None

    async def get_user_for_update(self, user_id):
        return self.current_user

    async def get_user_by_pairing_token_for_update(self, pairing_token):
        self.requested_code = pairing_token
        return self.target_user

    async def create_pair(self, *, user_a, user_b):
        self.created_with = (user_a, user_b)
        return self.pair
