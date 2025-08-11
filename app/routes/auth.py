from datetime import timedelta

import asyncpg
from asyncpg import Connection
from fastapi import APIRouter, HTTPException, status

from app.schemas import UserCreate, UserLogin, Token
from app.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from app.database import get_db_connection


router = APIRouter()


async def get_user(username: str, conn: Connection):
    user = await conn.fetchrow(
        "SELECT * FROM users WHERE username = $1", username
    )
    return user


async def create_user(user: UserCreate, conn: Connection):
    hashed_password = get_password_hash(user.password)
    try:
        new_user = await conn.fetchrow(
            """
            INSERT INTO users (username, hashed_password)
            VALUES ($1, $2)
            RETURNING id, username
            """,
            user.username,
            hashed_password,
        )
        return new_user
    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=400,
            detail="Username or email already registered",
        )


@router.post("/register", response_model=dict)
async def register(user: UserCreate):
    conn = await get_db_connection()
    try:
        new_user = await create_user(user, conn)
        return {
            "message": "User created successfully",
            "user": dict(new_user),
        }
    finally:
        await conn.close()


@router.post("/login", response_model=Token)
async def login(user: UserLogin):
    conn = await get_db_connection()
    try:
        cur_user = await get_user(user.username, conn)
        if not cur_user or not verify_password(user.password, cur_user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password"
            )

        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": cur_user["username"]}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}
    finally:
        await conn.close()
