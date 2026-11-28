provider "aws" {
    region = "ap-south-1"
}

variable "instance_type_ec2" {
  description = "The type of EC2 instance to create"
  type        = string
  default     = "t3.micro"
}

resource "aws_instance" "web_server" {
    ami           = "ami-01a00762f46d584a1"
    instance_type = var.instance_type_ec2
    tags = {
        Name = "Moved EC2 Instance"
    }
}

    moved {
        from = aws_instance.first_ec2_terraform
        to   = aws_instance.web_server
    }

