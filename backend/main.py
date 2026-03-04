from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
import os
from dotenv import load_dotenv

import models, schemas, crud
from database import engine, get_db

load_dotenv()

# Create database tables
models.Base.metadata.create_all(bind=engine)

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=os.getenv("PROJECT_NAME", "Task Manager API"),
    version="1.0.0",
    docs_url="/api/docs" if os.getenv("ENVIRONMENT") == "development" else None,
    redoc_url="/api/redoc" if os.getenv("ENVIRONMENT") == "development" else None,
)

# CORS Configuration
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health Check
@app.get("/health", response_model=schemas.HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint for container orchestration"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"
    
    return {
        "status": "healthy" if db_status == "healthy" else "unhealthy",
        "database": db_status,
        "environment": os.getenv("ENVIRONMENT", "production"),
        "version": "1.0.0",
    }

# Category Routes
@app.get("/api/v1/categories", response_model=List[schemas.Category])
async def read_categories(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    """Get all categories with pagination"""
    categories = crud.get_categories(db, skip=skip, limit=limit)
    return categories

@app.get("/api/v1/categories/{category_id}", response_model=schemas.Category)
async def read_category(category_id: int, db: Session = Depends(get_db)):
    """Get a specific category by ID"""
    db_category = crud.get_category(db, category_id=category_id)
    if db_category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return db_category

@app.post("/api/v1/categories", response_model=schemas.Category, status_code=status.HTTP_201_CREATED)
async def create_category(category: schemas.CategoryCreate, db: Session = Depends(get_db)):
    """Create a new category"""
    # Check if category with same name exists
    db_category = crud.get_category_by_name(db, name=category.name)
    if db_category:
        raise HTTPException(status_code=400, detail="Category name already exists")
    
    return crud.create_category(db=db, category=category)

@app.put("/api/v1/categories/{category_id}", response_model=schemas.Category)
async def update_category(
    category_id: int, 
    category: schemas.CategoryUpdate, 
    db: Session = Depends(get_db)
):
    """Update a category"""
    db_category = crud.update_category(db, category_id=category_id, category=category)
    if db_category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return db_category

@app.delete("/api/v1/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, db: Session = Depends(get_db)):
    """Delete a category"""
    deleted = crud.delete_category(db, category_id=category_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
    return None

# Task Routes
@app.get("/api/v1/tasks", response_model=List[schemas.TaskWithCategory])
async def read_tasks(
    skip: int = 0,
    limit: int = 100,
    completed: Optional[bool] = None,
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all tasks with optional filters"""
    tasks = crud.get_tasks(
        db, 
        skip=skip, 
        limit=limit, 
        completed=completed,
        category_id=category_id,
        search=search
    )
    return tasks

@app.get("/api/v1/tasks/{task_id}", response_model=schemas.TaskWithCategory)
async def read_task(task_id: int, db: Session = Depends(get_db)):
    """Get a specific task by ID"""
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task

@app.post("/api/v1/tasks", response_model=schemas.TaskWithCategory, status_code=status.HTTP_201_CREATED)
async def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    """Create a new task"""
    # Verify category exists if provided
    if task.category_id:
        db_category = crud.get_category(db, category_id=task.category_id)
        if not db_category:
            raise HTTPException(status_code=404, detail="Category not found")
    
    return crud.create_task(db=db, task=task)

@app.put("/api/v1/tasks/{task_id}", response_model=schemas.TaskWithCategory)
async def update_task(
    task_id: int, 
    task: schemas.TaskUpdate, 
    db: Session = Depends(get_db)
):
    """Update a task"""
    # Verify category exists if provided
    if task.category_id:
        db_category = crud.get_category(db, category_id=task.category_id)
        if not db_category:
            raise HTTPException(status_code=404, detail="Category not found")
    
    db_task = crud.update_task(db, task_id=task_id, task=task)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task

@app.delete("/api/v1/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task"""
    deleted = crud.delete_task(db, task_id=task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return None

@app.get("/api/v1/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get statistics about tasks"""
    total_tasks = db.query(models.Task).count()
    completed_tasks = db.query(models.Task).filter(models.Task.completed == True).count()
    pending_tasks = total_tasks - completed_tasks
    total_categories = db.query(models.Category).count()
    
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "completion_rate": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 2),
        "total_categories": total_categories
    }