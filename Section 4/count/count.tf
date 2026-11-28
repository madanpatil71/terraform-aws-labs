resource "aws_instance" "count_ec2" {
    ami           = "ami-01a00762f46d584a1"
    instance_type = "t2.micro"
    count         = 2
    tags = {
        Name = "CountEC2Instance"
    }
  
}