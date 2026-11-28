variable "username" {
    type        = number
    description = "This variable is used to create IAM user"
}

resource "aws_iam_user" "my_user" {
    name = var.username
}