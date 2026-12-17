# Dead-Letter Queue for failed report jobs
resource "aws_sqs_queue" "reports_dlq" {
  name              = "${var.project_name}-${var.environment}-reports-dlq"
  kms_master_key_id = aws_kms_key.app_key.id
}

# Main SQS Queue for async monthly reports
resource "aws_sqs_queue" "reports_queue" {
  name                       = "${var.project_name}-${var.environment}-reports-queue"
  visibility_timeout_seconds = 60
  kms_master_key_id          = aws_kms_key.app_key.id

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.reports_dlq.arn
    maxReceiveCount     = 3
  })
}

# Allow EventBridge to send messages to SQS
resource "aws_sqs_queue_policy" "reports_queue_policy" {
  queue_url = aws_sqs_queue.reports_queue.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowEventBridgeSendMessage"
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.reports_queue.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_cloudwatch_event_rule.monthly_report.arn
          }
        }
      }
    ]
  })
}

# EventBridge Rule: trigger on the 1st of every month at 00:00 UTC
resource "aws_cloudwatch_event_rule" "monthly_report" {
  name                = "${var.project_name}-${var.environment}-monthly-report"
  description         = "Triggers monthly financial report generation via SQS"
  schedule_expression = "cron(0 0 1 * ? *)"
}

resource "aws_cloudwatch_event_target" "sqs_report_target" {
  rule      = aws_cloudwatch_event_rule.monthly_report.name
  target_id = "SendToReportsSQS"
  arn       = aws_sqs_queue.reports_queue.arn
  input = jsonencode({
    action = "generate_monthly_reports"
  })
}