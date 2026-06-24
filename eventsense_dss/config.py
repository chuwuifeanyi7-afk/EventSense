import os

# Database configurations
# Defaults to local SQLite for easy execution, overrides via DATABASE_URL env var
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./eventsense.db")

# Security configurations for JWT
SECRET_KEY = os.getenv("SECRET_KEY", "70efb81f9a888c3e8cd8fae62939369fbc41d279cf44cb71c4c8d5be1dfcb71e")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 120

