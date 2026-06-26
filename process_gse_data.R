#' GSE273875数据处理脚本 - 智能格式检测版
#' 功能：自动检测文件格式并解压读取

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
gz_file <- paste0(file_name, ".rds.gz")
rds_file <- paste0(file_name, ".rds")

# 检查文件是否存在
if (!file.exists(gz_file)) {
  stop(paste("错误：未找到文件", gz_file))
}

cat("========== 文件信息 ==========\n")
cat("文件名称:", gz_file, "\n")
cat("文件大小:", file.size(gz_file) / 1024 / 1024, "MB\n\n")

# 尝试多种解压方法
cat("========== 尝试解压文件 ==========\n")

# 方法1：使用系统命令解压
cat("方法1: 使用系统命令解压...\n")
tryCatch({
  system(paste("gzip -d", gz_file))
  if (file.exists(rds_file)) {
    cat("✓ 系统命令解压成功！\n")
  } else {
    stop("系统命令解压后文件不存在")
  }
}, error = function(e) {
  cat("✗ 系统命令解压失败:", e$message, "\n")
})

# 如果方法1失败，尝试方法2
if (!file.exists(rds_file)) {
  cat("\n方法2: 使用R的gzcon解压...\n")
  tryCatch({
    gz_con <- gzfile(gz_file, "rb")
    raw_data <- readBin(gz_con, raw(), n = file.size(gz_file))
    close(gz_con)
    
    # 尝试保存为原始二进制文件
    output_file <- paste0(file_name, ".raw")
    writeBin(raw_data, output_file)
    cat("✓ 已读取原始数据，保存为:", output_file, "\n")
    
    # 检查文件头来识别格式
    file_header <- rawToChar(raw_data[1:100])
    cat("文件头信息:", substr(file_header, 1, 50), "\n")
    
    # 根据文件头判断格式
    if (grepl("^PK", file_header)) {
      cat("识别为ZIP格式\n")
      unzip(output_file, exdir = ".")
    } else if (grepl("^\\x1f\\x8b", file_header)) {
      cat("识别为GZIP格式（已解压）\n")
    } else if (grepl("^\\x52\\x44\\x53", file_header)) {
      cat("识别为RDS格式\n")
      file.rename(output_file, rds_file)
    } else if (grepl("^\\x00\\x00\\x00\\x0d\\x52\\x44\\x53", file_header)) {
      cat("识别为RDS格式（带版本号）\n")
      file.rename(output_file, rds_file)
    } else if (grepl("^\\x28\\x0a", file_header)) {
      cat("识别为RData格式\n")
      file.rename(output_file, paste0(file_name, ".RData"))
    } else {
      cat("无法识别格式，保存为原始文件\n")
    }
    
  }, error = function(e) {
    cat("✗ R解压失败:", e$message, "\n")
  })
}

# 检查是否成功解压
if (file.exists(rds_file)) {
  cat("\n========== 读取解压后的数据 ==========\n")
  
  tryCatch({
    rds_data <- readRDS(rds_file)
    
    cat("✓ 成功读取数据！\n\n")
    
    # 解读数据结构
    cat("========== 数据结构解读 ==========\n")
    cat("1. 数据类型：", class(rds_data), "\n\n")
    
    if (is.matrix(rds_data) || is.data.frame(rds_data) || is(rds_data, "SummarizedExperiment")) {
      cat("2. 数据维度：\n")
      print(dim(rds_data))
      cat("\n")
    }
    
    cat("3. 数据摘要：\n")
    if (is.data.frame(rds_data)) {
      print(summary(rds_data))
    } else if (is.matrix(rds_data)) {
      cat("矩阵类型:", typeof(rds_data), "\n")
      cat("行数:", nrow(rds_data), "\n")
      cat("列数:", ncol(rds_data), "\n")
      if (nrow(rds_data) > 0 && ncol(rds_data) > 0) {
        cat("前5行前5列预览:\n")
        print(rds_data[1:min(5, nrow(rds_data)), 1:min(5, ncol(rds_data))])
      }
    } else if (is.list(rds_data)) {
      cat("列表长度:", length(rds_data), "\n")
      cat("列表元素名称:", names(rds_data), "\n")
      for (i in seq_along(rds_data)) {
        cat("  元素", i, "(", names(rds_data)[i], "): ", class(rds_data[[i]]), "\n")
      }
    } else if (is(rds_data, "SummarizedExperiment")) {
      cat("这是一个SummarizedExperiment对象\n")
      cat("  - 表达矩阵维度:", dim(assay(rds_data)), "\n")
      cat("  - 特征数（基因）:", nrow(rowData(rds_data)), "\n")
      cat("  - 样本数:", ncol(colData(rds_data)), "\n")
    } else {
      cat("数据结构预览:\n")
      str(rds_data)
    }
    
    assign(file_name, rds_data, envir = .GlobalEnv)
    cat("\n数据已加载到变量:", file_name, "\n")
    
  }, error = function(e) {
    cat("✗ 读取RDS文件失败:", e$message, "\n")
    cat("文件可能不是标准RDS格式\n")
  })
  
  # 删除源.gz文件
  if (file.exists(gz_file)) {
    file.remove(gz_file)
    cat("\n已删除源文件:", gz_file, "\n")
  }
  
} else {
  cat("\n✗ 未能成功解压文件\n")
}

cat("\n========== 处理完成 ==========\n")