provider "aws" {
    region = "ap-south-1"
}

resource "aws_instance" "first_ec2_terraform" {
    ami           = "ami-01a00762f46d584a1"
    instance_type = var.instance_type_ec2
    tags = {
        Name = "MyFirstEC2Instance"
    }
}

output "instance_id" {
    value = aws_instance.first_ec2_terraform.id
}
