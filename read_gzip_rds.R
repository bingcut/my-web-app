#' GSE273875数据读取和UMAP可视化脚本
#' 文件实际上是GZIP压缩的RDS格式

setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 加载必要的包
cat("加载包...\n")
library(ggplot2)
library(Seurat)

# 文件路径
file_path <- "GSE273875_LTP_NIP_label_240622.rds"

# 读取GZIP压缩的RDS文件
cat("读取GZIP压缩的RDS文件...\n")
gz_con <- gzfile(file_path, "rb")
seurat_obj <- readRDS(gz_con)
close(gz_con)

cat("数据读取成功！\n")
cat("数据类型:", class(seurat_obj), "\n")

if (inherits(seurat_obj, "Seurat")) {
  cat("Seurat对象检测成功\n")
  cat("细胞数:", ncol(seurat_obj), "\n")
  cat("基因数:", nrow(seurat_obj), "\n")
  
  # 检查降维方法
  cat("降维方法:", names(seurat_obj@reductions), "\n")
  
  # 检查是否有UMAP
  if ("umap" %in% names(seurat_obj@reductions)) {
    cat("UMAP已存在\n")
    
    # 绘制样本UMAP
    cat("绘制样本UMAP图...\n")
    p1 <- DimPlot(seurat_obj, reduction = "umap", group.by = "orig.ident", label = TRUE) +
      ggtitle("样本UMAP图") +
      theme(plot.title = element_text(hjust = 0.5))
    ggsave("样本UMAP图.png", p1, width = 10, height = 8, dpi = 300)
    ggsave("样本UMAP图.pdf", p1, width = 10, height = 8)
    
    # 查找细胞类型列
    meta_cols <- colnames(seurat_obj@meta.data)
    cell_type_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster|annotation", 
                          meta_cols, ignore.case = TRUE)
    
    if (length(cell_type_cols) > 0) {
      cell_type_col <- meta_cols[cell_type_cols[1]]
      cat("找到细胞类型列:", cell_type_col, "\n")
      
      # 绘制细胞类型UMAP
      cat("绘制细胞类型UMAP图...\n")
      p2 <- DimPlot(seurat_obj, reduction = "umap", group.by = cell_type_col, label = TRUE) +
        ggtitle("细胞类型UMAP图") +
        theme(plot.title = element_text(hjust = 0.5))
      ggsave("细胞类型UMAP图.png", p2, width = 12, height = 10, dpi = 300)
      ggsave("细胞类型UMAP图.pdf", p2, width = 12, height = 10)
    } else {
      cat("未找到细胞类型注释列\n")
    }
    
  } else {
    cat("UMAP不存在，需要计算...\n")
    
    # 运行PCA和UMAP
    cat("运行NormalizeData...\n")
    seurat_obj <- NormalizeData(seurat_obj)
    
    cat("运行FindVariableFeatures...\n")
    seurat_obj <- FindVariableFeatures(seurat_obj)
    
    cat("运行ScaleData...\n")
    seurat_obj <- ScaleData(seurat_obj)
    
    cat("运行PCA...\n")
    seurat_obj <- RunPCA(seurat_obj, npcs = 20)
    
    cat("运行UMAP...\n")
    seurat_obj <- RunUMAP(seurat_obj, dims = 1:15)
    
    # 绘制样本UMAP
    p1 <- DimPlot(seurat_obj, reduction = "umap", group.by = "orig.ident") +
      ggtitle("样本UMAP图")
    ggsave("样本UMAP图.png", p1, width = 10, height = 8)
    
    # 检查细胞类型注释
    meta_cols <- colnames(seurat_obj@meta.data)
    cell_type_cols <- grep("cell.type|cell_type|CellType", meta_cols, ignore.case = TRUE)
    
    if (length(cell_type_cols) > 0) {
      p2 <- DimPlot(seurat_obj, reduction = "umap", group.by = meta_cols[cell_type_cols[1]]) +
        ggtitle("细胞类型UMAP图")
      ggsave("细胞类型UMAP图.png", p2, width = 12, height = 10)
    }
  }
  
  cat("\n完成！UMAP图已保存\n")
  
} else {
  cat("数据不是Seurat对象\n")
  str(seurat_obj, max.level = 1)
}