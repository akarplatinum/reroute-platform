"""Grant a short-lived upload to one exact private artifact key; never print AWS credentials."""
import sys,boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError,ClientError
key=sys.argv[1]
if not key.startswith('work-archive/20261116/film-v5/') or not key.endswith('.mp4'):raise SystemExit('Unexpected artifact key')
try:
 client=boto3.Session(region_name='us-east-1').client('s3',config=Config(signature_version='s3v4',connect_timeout=5,read_timeout=5,retries={'max_attempts':1}))
 print(client.generate_presigned_url('put_object',Params={'Bucket':'reroute-brief-895576357705','Key':key},ExpiresIn=600,HttpMethod='PUT'))
except (BotoCoreError,ClientError) as e:raise SystemExit(type(e).__name__+': unable to prepare scoped transfer')
