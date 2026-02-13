import subprocess
import sys

# uruchamia serwer uvicorn bez wpisywania upiora w terminalu

def run():
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "app.main:app", "--reload"
    ])

if __name__ == "__main__":
    run()