from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.user import User, UserRole

class UserRepository:
    def __init__ (self, db:Session):
        self.db = db
    def get_by_email(self, email:str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = self.db.execute(stmt).scalar_one_or_none()
        return result
    def get_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()
    # cette méthode est pour creer l'admin pour le moment
    def create_admin(self, email:str, hashed_password:str, name:str | None=None, role: UserRole = UserRole.ADMIN, must_change_password: bool = False) -> User:
        user = User(
            email=email, 
            hashed_password=hashed_password, 
            name=name, 
            role=role, 
            is_active=True,
            must_change_password=must_change_password)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    # cette methode est generique pour creer un utilisateur plutard
    def create_user(self, email:str, hashed_password:str, name:str | None=None, role:str="admin", must_change_password: bool = False) -> User:
        user = User(
            email=email, 
            hashed_password=hashed_password, 
            name=name, 
            role=role, 
            is_active=True,
            must_change_password=must_change_password)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user