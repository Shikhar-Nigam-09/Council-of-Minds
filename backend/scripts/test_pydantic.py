from pydantic import BaseModel, EmailStr

class TestModel(BaseModel):
    email: EmailStr

try:
    m = TestModel(email="[test1@gmail.com](mailto:test1@gmail.com)")
    print(m)
except Exception as e:
    print(e)
