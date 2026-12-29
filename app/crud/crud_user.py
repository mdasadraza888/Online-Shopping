from sqlalchemy.orm import Session
from uuid import uuid4


from app.schemas.user import UserRequest, UserUpdate, UserResponse
from app.models.user import RoleType, User
from app.core.security import get_hash_password
from app.core import encryption

def get_user(db: Session, email: str): 
    hmac_email = encryption.hmac_hashed_data(data=email)
    return db.query(User).filter(User.hmac_email == hmac_email).first() # To get the user information i need to implemet hamc first then compare the provided email to find the particular user.

def get_user_by_user_id(db: Session, user_id: str):
    return db.query(User).filter(User.user_id == user_id).first()

def create_user(db: Session, user: UserRequest) -> UserResponse:
    try:
        encrypted_phone = encryption.hmac_hashed_data(data=user.phone) if user.phone else None
        password_hash = get_hash_password(user.password)
        new_user = User(
            name=encryption.encrypt_data(data=user.name),
            email=encryption.encrypt_data(data=user.email),
            password_hash=password_hash,
            phone=encrypted_phone,
            role=RoleType.CUSTOMER,
            user_id=str(uuid4()),
            hmac_email=encryption.hmac_hashed_data(data=user.email)
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except Exception:
        db.rollback()
        raise

def update_user(db: Session, email: str, payload: UserUpdate) -> UserResponse:
    try:
        db_user = get_user(db=db, email=email)
        if not db_user:
            return {"message": "The user does not exist in data."}

        data = payload.model_dump(exclude_unset=True, exclude_none=True)

        if "password" in data:
            data["password_hash"] = get_hash_password(data.pop("password"))

        for key, value in data.items():
            setattr(db_user, key, value) # change here some code to updated data should be store in encryption.

        db.commit()
        db.refresh(db_user)

        return db_user
    except ValueError:
        db.rollback()
        return {"status": "unsuccessfull", "message": "Please enter valid information"}
    except Exception as server_error:
        return {"status": "unsuccessfull", "message": f"{str(server_error)}"}

def delete_user(db: Session, email: str) -> dict:
    try:
        db_user = get_user(email=email)
        if not db_user:
            return {"message": "You account does not exist."}

        db.delete(db_user)
        db.commit()
        return {"message": "your account has been deleted."}
    except ValueError:
            db.rollback()
            return {"status": "unsuccessfull", "message": "Please enter valid information"}
    except Exception as server_error:
        return {"status": "unsuccessfull", "message": f"{str(server_error)}"}
    finally:
        db.close()
