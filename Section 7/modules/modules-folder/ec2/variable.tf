variable "ami" {
  description = "The AMI ID for the EC2 instance"
  type        = string
  default     = "ami-04394a3a96907e9ec"
}

variable "instance_type" {
  description = "The instance type for the EC2 instance"
  type        = string
  default     = "t3.micro"
}

variable "region" {
  description = "The AWS region to deploy resources"
  type        = string
  default     = "ap-south-1"
}