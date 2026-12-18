from pydantic import BaseModel,Field,EmailStr
class Student(BaseModel):
    name:str
    email:EmailStr
    gpa:float=Field(gt=0 , lt=10)

new_student={'name':23,'email':'snu234@gmail.com','gpa':11}   
stud=Student(**new_student)
print(stud) 