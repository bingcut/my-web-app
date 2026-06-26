#' GSE273875 UMAP可视化脚本
#' 功能：读取数据并绘制样本UMAP图和细胞类型UMAP图

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 加载必要的包
cat("加载必要的包...\n")
if (!require("ggplot2")) install.packages("ggplot2", dependencies = TRUE)
if (!require("Seurat")) install.packages("Seurat", dependencies = TRUE)
if (!require("dplyr")) install.packages("dplyr", dependencies = TRUE)

library(ggplot2)
library(Seurat)
library(dplyr)

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
rds_file <- paste0(file_name, ".rds")

# 检查文件是否存在
if (!file.exists(rds_file)) {
  stop(paste("错误：未找到文件", rds_file))
}

# 读取数据
cat("读取数据...\n")
start_time <- Sys.time()
seurat_obj <- readRDS(rds_file)
end_time <- Sys.time()
cat("数据读取完成！耗时:", round(difftime(end_time, start_time, units = "secs"), 2), "秒\n")

# 检查数据结构
cat("\n数据结构检查:\n")
cat("数据类型:", class(seurat_obj), "\n")
if (inherits(seurat_obj, "Seurat")) {
  cat("Seurat对象检测成功！\n")
  cat("细胞数:", ncol(seurat_obj), "\n")
  cat("基因数:", nrow(seurat_obj), "\n")
  
  # 检查元数据
  cat("\n元数据列名:", colnames(seurat_obj@meta.data), "\n")
  
  # 检查是否已有UMAP
  if ("umap" %in% names(seurat_obj@reductions)) {
    cat("\n✓ 数据中已存在UMAP降维结果\n")
  } else {
    cat("\n✗ 数据中未找到UMAP，需要运行PCA和UMAP...\n")
    
    # 运行PCA
    cat("运行PCA...\n")
    seurat_obj <- NormalizeData(seurat_obj)
    seurat_obj <- FindVariableFeatures(seurat_obj)
    seurat_obj <- ScaleData(seurat_obj)
    seurat_obj <- RunPCA(seurat_obj, features = VariableFeatures(object = seurat_obj))
    
    # 运行UMAP
    cat("运行UMAP...\n")
    seurat_obj <- RunUMAP(seurat_obj, dims = 1:30)
  }
  
  # 检查注释信息
  cat("\n检查注释信息:\n")
  
  # 查找细胞类型注释列
  cell_type_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster|cluster", 
                        colnames(seurat_obj@meta.data), ignore.case = TRUE)
  if (length(cell_type_cols) > 0) {
    cat("找到细胞类型注释列:", colnames(seurat_obj@meta.data)[cell_type_cols], "\n")
    cell_type_col <- colnames(seurat_obj@meta.data)[cell_type_cols[1]]
  } else {
    cat("未找到细胞类型注释列\n")
    cell_type_col <- NULL
  }
  
  # 查找样本注释列
  sample_cols <- grep("sample|Sample|orig.ident", colnames(seurat_obj@meta.data), ignore.case = TRUE)
  if (length(sample_cols) > 0) {
    cat("找到样本注释列:", colnames(seurat_obj@meta.data)[sample_cols], "\n")
    sample_col <- colnames(seurat_obj@meta.data)[sample_cols[1]]
  } else {
    cat("未找到样本注释列，使用orig.ident\n")
    sample_col <- "orig.ident"
  }
  
  # 提取UMAP坐标
  cat("\n提取UMAP坐标...\n")
  umap_df <- as.data.frame(seurat_obj@reductions$umap@cell.embeddings)
  colnames(umap_df) <- c("UMAP_1", "UMAP_2")
  umap_df$sample <- seurat_obj@meta.data[[sample_col]]
  
  if (!is.null(cell_type_col)) {
    umap_df$cell_type <- seurat_obj@meta.data[[cell_type_col]]
  }
  
  # 绘制样本UMAP图
  cat("\n绘制样本UMAP图...\n")
  p_sample <- ggplot(umap_df, aes(x = UMAP_1, y = UMAP_2, color = sample)) +
    geom_point(size = 0.5) +
    theme_minimal() +
    labs(title = "样本UMAP图", x = "UMAP_1", y = "UMAP_2", color = "样本") +
    theme(plot.title = element_text(hjust = 0.5))
  
  ggsave("样本UMAP图.pdf", p_sample, width = 8, height = 6)
  ggsave("样本UMAP图.png", p_sample, width = 8, height = 6, dpi = 300)
  cat("✓ 样本UMAP图已保存\n")
  
  # 绘制细胞类型UMAP图
  if (!is.null(cell_type_col)) {
    cat("绘制细胞类型UMAP图...\n")
    p_celltype <- ggplot(umap_df, aes(x = UMAP_1, y = UMAP_2, color = cell_type)) +
      geom_point(size = 0.5) +
      theme_minimal() +
      labs(title = "细胞类型UMAP图", x = "UMAP_1", y = "UMAP_2", color = "细胞类型") +
      theme(plot.title = element_text(hjust = 0.5)) +
      guides(color = guide_legend(override.aes = list(size = 3)))
    
    ggsave("细胞类型UMAP图.pdf", p_celltype, width = 10, height = 8)
    ggsave("细胞类型UMAP图.png", p_celltype, width = 10, height = 8, dpi = 300)
    cat("✓ 细胞类型UMAP图已保存\n")
  } else {
    cat("跳过细胞类型UMAP图（未找到细胞类型注释）\n")
  }
  
  # 输出统计信息
  cat("\n========== 统计信息 ==========\n")
  cat("总细胞数:", nrow(umap_df), "\n")
  cat("样本数:", length(unique(umap_df$sample)), "\n")
  if (!is.null(cell_type_col)) {
    cat("细胞类型数:", length(unique(umap_df$cell_type)), "\n")
    cat("细胞类型分布:\n")
    print(table(umap_df$cell_type))
  }
  
  cat("\n========== 完成 ==========\n")
  cat("UMAP图已保存到目录:", getwd(), "\n")
  
} else {
  cat("数据不是Seurat对象，尝试其他格式...\n")
  
  # 尝试其他格式
  if (is.list(seurat_obj)) {
    cat("数据是列表格式\n")
    print(names(seurat_obj))
  }
  
  # 如果是矩阵，创建简单的Seurat对象
  if (is.matrix(seurat_obj)) {
    cat("数据是矩阵格式，创建Seurat对象...\n")
    seurat_obj <- CreateSeuratObject(counts = seurat_obj)
    
    # 运行PCA和UMAP
    seurat_obj <- NormalizeData(seurat_obj)
    seurat_obj <- FindVariableFeatures(seurat_obj)
    seurat_obj <- ScaleData(seurat_obj)
    seurat_obj <- RunPCA(seurat_obj, features = VariableFeatures(object = seurat_obj))
    seurat_obj <- RunUMAP(seurat_obj, dims = 1:30)
    
    # 绘制UMAP
    umap_df <- as.data.frame(seurat_obj@reductions$umap@cell.embeddings)
    colnames(umap_df) <- c("UMAP_1", "UMAP_2")
    
    p <- ggplot(umap_df, aes(x = UMAP_1, y = UMAP_2)) +
      geom_point(size = 0.5) +
      theme_minimal() +
      labs(title = "UMAP图", x = "UMAP_1", y = "UMAP_2") +
      theme(plot.title = element_text(hjust = 0.5))
    
    ggsave("UMAP图.pdf", p, width = 8, height = 6)
    ggsave("UMAP图.png", p, width = 8, height = 6, dpi = 300)
    cat("✓ UMAP图已保存\n")
  }
}