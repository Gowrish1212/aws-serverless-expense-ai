variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project prefix for naming AWS resources"
  type        = string
  default     = "expense-ai"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

variable "bedrock_model_id" {
  description = "Amazon Bedrock foundation model ID for spending insights"
  type        = string
  default     = "apac.amazon.nova-micro-v1:0"
}