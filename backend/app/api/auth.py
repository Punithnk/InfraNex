from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi.security import OAuth2PasswordRequestForm
from app.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models import Organization, Role, User
from app.schemas import LoginIn, SignupIn, TokenOut, UserCreate, UserOut
from app.security.auth import create_access_token, hash_password, verify_password

router = APIRouter(tags=["authentication"])


def token_response(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(str(user.id), str(user.organization_id)), user=user)


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: SignupIn, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email is already registered")
    organization = Organization(name=payload.organization_name.strip())
    user = User(organization=organization, full_name=payload.full_name.strip(), email=email, password_hash=hash_password(payload.password), role=Role.admin)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    db.refresh(user)
    return token_response(user)


@router.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(payload.email).lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password", headers={"WWW-Authenticate": "Bearer"})
    return token_response(user)


@router.post("/auth/token", response_model=TokenOut, include_in_schema=True)
def oauth_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return login(LoginIn(email=form_data.username, password=form_data.password), db)


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, user: User = Depends(require_roles(Role.admin)), db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email is already registered")
    created = User(organization_id=user.organization_id, full_name=payload.full_name.strip(), email=email, password_hash=hash_password(payload.password), role=payload.role)
    db.add(created)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    db.refresh(created)
    return created


@router.get("/users", response_model=list[UserOut])
def list_users(user: User = Depends(require_roles(Role.admin, Role.manager)), db: Session = Depends(get_db)):
    return db.query(User).filter(User.organization_id == user.organization_id).order_by(User.full_name).all()

