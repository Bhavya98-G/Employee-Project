from sqlmodel import SQLModel, Field, create_engine, Relationship, select   
from typing import Generic, Optional, List, Annotated, TypeVar
from datetime import datetime, timezone
from pydantic import BaseModel
from fastapi import Depends, HTTPException
from sqlmodel import Session
from fastapi import FastAPI
from contextlib import asynccontextmanager



class Employee(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    role: str
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    projects: List["Project"] = Relationship(back_populates="employee")

class EmployeeCreate(BaseModel):
    name: str
    role: str


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: str
    employee_id: Optional[int] = Field(default=None, foreign_key="employee.id")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    employee: Optional[Employee] = Relationship(back_populates="projects")

class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    employee_id: int

DATABASE_URL = "mysql+pymysql://root:password@localhost/company_db"
connect_args = {"check_same_thread": False}
engine = create_engine(
    DATABASE_URL,
    echo=True  # shows SQL queries (great for learning)
)
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
SessionDep = Annotated[Session, Depends(get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(
    root_path="/api/v1",
    lifespan=lifespan
)

T = TypeVar("T") 
class Response(BaseModel, Generic[T]):
    data: T

@app.post("/employees/", response_model=Response[Employee], status_code=201)
async def create_employee(
    session: SessionDep,
    employee_create: EmployeeCreate
):
    employee = Employee(
        name=employee_create.name,
        role=employee_create.role
    )
    session.add(employee)
    session.commit()
    session.refresh(employee)
    return Response(data=employee)

@app.get("/employees", response_model=Response[List[Employee]])
def get_employees(session: SessionDep,):
    employees = session.exec(select(Employee)).all()
    return Response(data=employees)

@app.get("/employees/{id}", response_model=Response[Employee])
async def get_employee(id: int, session: SessionDep):
    employee = session.get(Employee, id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return Response(data=employee)

@app.put("/employees/{id}", response_model=Response[Employee])
async def update_employee(
    id: int,
    employee_update: EmployeeCreate,
    session: SessionDep
):
    employee = session.get(Employee, id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee.name = employee_update.name
    employee.role = employee_update.role

    session.add(employee)
    session.commit()
    session.refresh(employee)
    return Response(data=employee)
@app.delete("/employees/{id}", status_code=204)
async def delete_employee(id: int, session: SessionDep):
    employee = session.get(Employee, id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    session.delete(employee)
    session.commit()
    return Response(data=employee)

@app.post("/projects", response_model=Response[Project], status_code=201)
async def create_project(
    project: ProjectCreate,
    session: SessionDep
):
    employee = session.get(Employee, project.employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    db_project = Project(
        name=project.name,
        description=project.description,
        employee_id=project.employee_id
    )
    session.add(db_project)
    session.commit()
    session.refresh(db_project)
    return Response(data=db_project)

@app.get("/projects", response_model=Response[list[Project]])
async def get_projects(session: SessionDep):
    projects = session.exec(select(Project)).all()
    return Response(data=projects)

@app.put("/projects/{id}", response_model=Response[Project])
async def update_project(
    id: int,
    project_update: ProjectCreate,
    session: SessionDep
):
    project = session.get(Project, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    employee = session.get(Employee, project_update.employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    project.name = project_update.name
    project.description = project_update.description
    project.employee_id = project_update.employee_id

    session.add(project)
    session.commit()
    session.refresh(project)
    return Response(data=project)
@app.delete("/projects/{id}", status_code=204)
async def delete_project(id: int, session: SessionDep):
    project = session.get(Project, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    session.delete(project)
    session.commit()
    return Response(data=project)


