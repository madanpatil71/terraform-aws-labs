variable "condition" {
  default = "development"
}

resource "aws_instance" "conditional_ec2" {
  ami           = "ami-01a00762f46d584a1"
  instance_type = "t2.micro"
  count         = var.condition == "development" ? 1 : 0
  tags = {
    Name = "ConditionalEC2Instance"
  }
}