from fastapi import APIRouter, HTTPException
from models.user_schema import RegisterUser, LoginUser
from database.user_collection import user_collection
from auth.password_utils import hash_password, verify_password
from auth.auth_handler import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register")
async def register(user: RegisterUser):
    
    existing_user = await user_collection.find_one({
        "email": user.email
    })
    
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="User already exists"
        )
        
    hashed_password = hash_password(user.password)
    
    new_user = {
        "name": user.name,
        "email": user.email,
        "password": hashed_password
    }
    
    result = await user_collection.insert_one(new_user)
    
    token = create_access_token({
        "id": str(result.inserted_id),
        "email": user.email
    })
    
    return {
        "message": "User created",
        "token": token
    }
    
@router.post("/login")
async def login(user: LoginUser):
    
    existing_user = await user_collection.find_one({
        "email": user.email
    })
    
    if not existing_user:
        raise HTTPException(
            status_code=400,
            detail="Invalid credentials"
        )

    valid_password = verify_password(
        user.password,
        existing_user["password"]
    )

    if not valid_password:
        raise HTTPException(
            status_code=400,
            detail="Invalid credentials"
        )

    token = create_access_token({
        "id": str(existing_user["_id"]),
        "email": existing_user["email"]
    })

    return {
        "message": "Login successful",
        "token": token
    }