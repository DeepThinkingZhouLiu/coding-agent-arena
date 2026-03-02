import uvicorn
from arena.config import HOST, PORT

if __name__ == "__main__":
    uvicorn.run("arena.app:app", host=HOST, port=PORT, reload=True)
