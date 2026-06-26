#' 文件格式检测脚本 - 不完整加载

setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

cat("========== 文件格式检测 ==========\n")

# 文件信息
file_name <- "GSE273875_LTP_NIP_label_240622.rds"
cat(sprintf("文件: %s\n", file_name))
cat(sprintf("大小: %.2f GB\n", file.size(file_name) / 1024^3))

# 读取文件头来判断格式
cat("\n读取文件头...\n")
con <- file(file_name, "rb")
header <- readBin(con, raw(), n = 50)
close(con)

# 检查文件头
cat("文件头 (十六进制):\n")
print(header)

# 转换为字符查看
header_str <- rawToChar(header)
cat("\n文件头 (字符):\n")
print(header_str)

# 判断格式
cat("\n格式判断:\n")
if (all(header[1:3] == as.raw(c(0x52, 0x44, 0x53)))) {
  cat("✓ RDS格式（R Data Serialization）\n")
} else if (all(header[1:2] == as.raw(c(0x28, 0x0a)))) {
  cat("✓ RData格式\n")
} else if (all(header[1:4] == as.raw(c(0x00, 0x00, 0x00, 0x0d))) && 
           all(header[5:7] == as.raw(c(0x52, 0x44, 0x53)))) {
  cat("✓ RDS格式（带版本号）\n")
} else {
  cat("? 未知格式\n")
}

cat("\n========== 检测完成 ==========\n")