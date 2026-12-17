output "api_gateway_url" {
  description = "Base URL for the REST API Gateway"
  value       = aws_api_gateway_stage.api.invoke_url
}

output "cloudfront_url" {
  description = "HTTPS URL for the hosted frontend"
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
}

output "cloudfront_distribution_id" {
  description = "CloudFront Distribution ID (for cache invalidation)"
  value       = aws_cloudfront_distribution.frontend.id
}

output "frontend_bucket_name" {
  description = "S3 bucket name for frontend files"
  value       = aws_s3_bucket.frontend.bucket
}

output "receipts_bucket_name" {
  description = "S3 bucket name for private receipts & reports"
  value       = aws_s3_bucket.receipts.bucket
}

output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = aws_cognito_user_pool.users.id
}

output "cognito_client_id" {
  description = "Cognito Web App Client ID"
  value       = aws_cognito_user_pool_client.web_client.id
}

output "dynamodb_table_name" {
  description = "DynamoDB table name"
  value       = aws_dynamodb_table.expense_table.name
}