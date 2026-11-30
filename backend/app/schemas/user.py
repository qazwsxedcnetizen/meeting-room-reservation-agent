from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    role: str
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    status: int

    model_config = ConfigDict(from_attributes=True)


class UserUpdateRequest(BaseModel):
    """改自己的资料。role / status 只有管理员能改，见 UserAdminUpdateRequest"""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None


class UserAdminUpdateRequest(BaseModel):
    """管理员改用户：可以改角色和状态"""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: str | None = None
    status: int | None = None


class UserCreateRequest(BaseModel):
    username: str
    password: str = "123"
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: str = "student"
    status: int = 1


class PasswordUpdateRequest(BaseModel):
    old_password: str
    new_password: str
