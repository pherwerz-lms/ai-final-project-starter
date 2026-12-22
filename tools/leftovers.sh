#!/usr/bin/env bash
# Counts what is left after terraform destroy: first by tag, then service by service.
#   bash tools/leftovers.sh PROJECT      PROJECT is the value of your tag "project"
set -euo pipefail

echo "with the tag:  $(aws resourcegroupstaggingapi get-resources --tag-filters "Key=project,Values=$1" --query 'length(ResourceTagMappingList)')"
echo "functions:     $(aws lambda list-functions --query 'length(Functions)')"
echo "log groups:    $(aws logs describe-log-groups --query 'length(logGroups)')"
echo "secrets:       $(aws secretsmanager list-secrets --query 'length(SecretList)')"
echo "roles:         $(aws iam list-roles --query "length(Roles[?starts_with(RoleName, '$1')])")"
echo "machines:      $(aws ec2 describe-instances --filters Name=instance-state-name,Values=pending,running,stopping,stopped --query 'length(Reservations[].Instances[])')"
echo "databases:     $(aws rds describe-db-instances --query 'length(DBInstances)')"
echo "buckets:       $(aws s3api list-buckets --query 'length(Buckets)')"
