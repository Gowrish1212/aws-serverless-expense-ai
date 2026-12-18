terraform {
  backend "s3" {
    bucket  = "expense-ai-tfstate-908861959713"
    key     = "expense-ai/dev/terraform.tfstate"
    region  = "ap-south-1"
    encrypt = true
  }
}
