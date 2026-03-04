from pydantic import BaseModel, Field, ConfigDict, validator
from datetime import datetime
from typing import Optional, List

# Category Schemas
class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    color: str = Field(default="#6366f1", pattern="^#[0-9a-fA-F]{6}$")

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    color: Optional[str] = Field(None, pattern="^#[0-9a-fA-F]{6}$")

class Category(CategoryBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

# Task Schemas
class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    completed: bool = False
    priority: int = Field(1, ge=1, le=3)
    due_date: Optional[datetime] = None
    category_id: Optional[int] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1, le=3)
    due_date: Optional[datetime] = None
    category_id: Optional[int] = None

class Task(TaskBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    category: Optional[Category] = None
    
    model_config = ConfigDict(from_attributes=True)

# Response Schemas
class TaskWithCategory(Task):
    category_name: Optional[str] = None
    
    @validator('category_name', always=True)
    def set_category_name(cls, v, values):
        if 'category' in values and values['category']:
            return values['category'].name
        return None

class CategoryWithTasks(Category):
    tasks: List[Task] = []

class HealthResponse(BaseModel):
    status: str
    database: str
    environment: str
    version: str = "1.0.0"