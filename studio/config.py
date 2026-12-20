import os
from dotenv import load_dotenv
load_dotenv()
def env(k,d=None): return os.getenv(k,d)
VIDEO_SECONDS=int(env('VIDEO_SECONDS','42'))
FPS=int(env('FPS','24'))
OUTPUT_DIR=env('OUTPUT_DIR','output')
DATABASE_PATH=env('DATABASE_PATH','studio.db')
PUBLISH=env('PUBLISH_TO_YOUTUBE','false').lower()=='true'
PRIVACY=env('YOUTUBE_PRIVACY_STATUS','private')
