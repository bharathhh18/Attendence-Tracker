from pydantic import BaseModel, Field, EmailStr


# USER REGISTRATION
class RegisterData(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    email: EmailStr

    password: str = Field(min_length=8, max_length=128)


# USER LOGIN
class LoginData(BaseModel):
    email: EmailStr

    password: str = Field(min_length=1, max_length=128)


# SUBJECT DATA
class SubjectData(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    estimated: int = Field(ge=1)

    conducted: int = Field(ge=0)

    attended: int = Field(ge=0)