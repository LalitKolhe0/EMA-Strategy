import io
import pandas as pd
from supabase import create_client
class Storage:
    def __init__(self,url,key,bucket): self.bucket=create_client(url,key).storage.from_(bucket)
    def read(self,path):
        try: return pd.read_parquet(io.BytesIO(self.bucket.download(path)))
        except Exception as e:
            if '404' in str(e) or 'not found' in str(e).lower(): return None
            raise
    def write(self,path,frame):
        buf=io.BytesIO(); frame.to_parquet(buf,index=True)
        self.bucket.upload(path,buf.getvalue(),{'content-type':'application/octet-stream','upsert':'true'})
