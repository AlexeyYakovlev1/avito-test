import pytest
from fastapi import status


# Успешный _info
@pytest.mark.asyncio
async def test_info(client):
    res = await client.get("/_info")

    assert res.status_code == status.HTTP_200_OK