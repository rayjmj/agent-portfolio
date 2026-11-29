"""用户与角色模型。"""

from typing import Literal

from pydantic import BaseModel

Role = Literal["customer", "analyst"]


class User(BaseModel):
    id: str
    name: str
    role: Role
