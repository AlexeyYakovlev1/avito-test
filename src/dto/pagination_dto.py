from pydantic import BaseModel


class PaginationOut(BaseModel):
    page: int
    pageSize: int
    total: int