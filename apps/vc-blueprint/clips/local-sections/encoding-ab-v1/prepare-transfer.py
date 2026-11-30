import boto3,json
from botocore.config import Config
client=boto3.Session(region_name='us-east-1').client('s3',config=Config(signature_version='s3v4',connect_timeout=5,read_timeout=5,retries={'max_attempts':1}))
names=['A_veryfast_crf18.mp4','B_slow_8Mbps.mp4','C_slow_crf18.mp4','encoding-comparison.mp4']
print(json.dumps({name:client.generate_presigned_url('put_object',Params={'Bucket':'reroute-brief-895576357705','Key':'work-archive/20261116/film-v5/encoding-ab-v1/'+name},ExpiresIn=600,HttpMethod='PUT') for name in names}))
