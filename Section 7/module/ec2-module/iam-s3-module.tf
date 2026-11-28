provider "aws" {
  region = "ap-south-1"
}

# module "iam_account" {
#   source  = "terraform-aws-modules/iam/aws//modules/iam-account"
#   version = "6.8.2"

#   account_alias = "madan-terraform-2026"

#   max_password_age               = 90
#   minimum_password_length        = 24
#   password_reuse_prevention      = 3
#   allow_users_to_change_password = true
#   require_lowercase_characters   = true
#   require_uppercase_characters   = true
#   require_numbers                = true
#   require_symbols                = true
# }

module "s3_bucket" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "5.17.0"

  bucket        = "madan-terraform-2026-bucket"
  force_destroy = true

  versioning = {
    enabled = true
  }
}
