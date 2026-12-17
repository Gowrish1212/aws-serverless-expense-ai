locals {
  lambda_names = ["expenses", "budgets", "receipts", "ai_insights", "reports"]
}

resource "aws_cloudwatch_log_group" "lambda_logs" {
  for_each          = toset(local.lambda_names)
  name              = "/aws/lambda/${var.project_name}-${var.environment}-${each.key}"
  retention_in_days = 14
  kms_key_id        = aws_kms_key.app_key.arn
}

# Alarm if any message lands in the Reports DLQ
resource "aws_cloudwatch_metric_alarm" "dlq_messages" {
  alarm_name          = "${var.project_name}-${var.environment}-dlq-not-empty"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = 300
  statistic           = "Maximum"
  threshold           = 0
  alarm_description   = "Triggers when a report generation job fails and enters the DLQ"

  dimensions = {
    QueueName = aws_sqs_queue.reports_dlq.name
  }
}

# Alarm on Lambda errors for the expenses handler
resource "aws_cloudwatch_metric_alarm" "expenses_errors" {
  alarm_name          = "${var.project_name}-${var.environment}-expenses-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "Triggers when the expenses Lambda throws an error"

  dimensions = {
    FunctionName = aws_lambda_function.handlers["expenses"].function_name
  }
}