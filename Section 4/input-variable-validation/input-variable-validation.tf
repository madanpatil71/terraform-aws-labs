provider "aws" {
  region = "ap-south-1"
}

variable "s3_bucket_name" {
  description = "Name of the S3 bucket to create"
  type        = string
  default     = "my-tf-test-bucket6567568798099890"

  validation {
    condition     = length(var.s3_bucket_name) >= 3 && length(var.s3_bucket_name) <= 63
    error_message = "The S3 bucket name must be between 3 and 63 characters long."
  }
}

resource "aws_s3_bucket" "test_bucket" {
  bucket = var.s3_bucket_name

  tags = {
    Name        = "My bucket"
    Environment = "Dev"
  }
}
