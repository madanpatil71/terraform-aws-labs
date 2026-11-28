# If you want one more: create an aws_s3_bucket, then an aws_s3_bucket_versioning that uses bucket = aws_s3_bucket.x.id, 
# then an aws_s3_object that uploads a file into it. Output the bucket’s arn and bucket_regional_domain_name.
#  S3 storage for a few small files is effectively free.

