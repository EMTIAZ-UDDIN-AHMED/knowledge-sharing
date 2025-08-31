import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from pythonjsonlogger import jsonlogger

from .api import router as api_router

# 1. Configure logging
# Get the root logger
logger = logging.getLogger()
# Remove existing handlers to avoid duplicate logs
if logger.hasHandlers():
    logger.handlers.clear()

logHandler = logging.StreamHandler()
# Use our custom JSON formatter
formatter = jsonlogger.JsonFormatter(
    '%(asctime)s %(name)s %(levelname)s %(message)s'
)
logHandler.setFormatter(formatter)
logger.addHandler(logHandler)
logger.setLevel(logging.INFO)


# 2. Define the lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # This part runs on startup
    logger.info("API is starting up...")
    yield
    # This part runs on shutdown
    logger.info("API is shutting down...")


# 3. Create the FastAPI app instance
app = FastAPI(title="Just Move In API", lifespan=lifespan)

# 4. Add middleware and routers
# NOTE: Middleware is executed in the reverse order it is added.
# The instrumentator should come before CORS if you want to measure
# the latency added by the CORS middleware itself.

# Expose /metrics endpoint
Instrumentator().instrument(app).expose(app)

# Add CORS middleware to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the API router
app.include_router(api_router, prefix="/api/v1")

# Add a root endpoint for basic health check
@app.get("/")
def read_root():
    logger.info("Root endpoint was called.")
    return {"message": "Just Move In API is running"}
