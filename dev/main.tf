module "file" {
  source = "../modules/file"
  name   = var.env
}

output "path" {
  value = module.file.file_path
}
