variable "aws_region" {
  description = "AWS region where the S3 bucket should be created"
  type        = string
  default     = "ap-south-1"
}

provider "aws" {
  region = var.aws_region
}


variable "s3_bucket_name" {
  description = "Name of the S3 bucket to create"
  type        = string
}


resource "aws_s3_bucket" "teth" {
  bucket = var.s3_bucket_name


  lifecycle {
    precondition {
      condition     = length(var.s3_bucket_name) >= 3 && length(var.s3_bucket_name) <= 63
      error_message = "The S3 bucket name must be between 3 and 63 characters long."
    }

    postcondition {
      condition     = self.bucket_namespace == "global"
      error_message = "Expected bucket_namespace to be global, got ${self.bucket_namespace}."
    }
  }
}


