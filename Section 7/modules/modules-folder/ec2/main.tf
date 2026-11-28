terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.69.1"
    }
  }
}

resource "aws_instance" "example" {
  ami           = var.ami
  instance_type = var.instance_type
}
