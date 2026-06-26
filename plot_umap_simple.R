#' GSE273875 UMAP可视化脚本 - 简化版
#' 假设数据已经是Seurat对象并可能包含UMAP

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 加载必要的包
library(ggplot2)
library(Seurat)

# 定义文件名
rds_file <- "GSE273875_LTP_NIP_label_240622.rds"

# 读取数据
cat("读取数据...\n")
seurat_obj <- readRDS(rds_file)
cat("数据读取完成！\n")

# 检查数据结构
if (inherits(seurat_obj, "Seurat")) {
  cat("Seurat对象检测成功\n")
  
  # 检查是否有UMAP
  if ("umap" %in% names(seurat_obj@reductions)) {
    cat("UMAP已存在\n")
    
    # 绘制样本UMAP
    cat("绘制样本UMAP...\n")
    p1 <- DimPlot(seurat_obj, reduction = "umap", group.by = "orig.ident", label = TRUE) +
      ggtitle("样本UMAP图")
    ggsave("样本UMAP图.png", p1, width = 10, height = 8, dpi = 300)
    ggsave("样本UMAP图.pdf", p1, width = 10, height = 8)
    
    # 查找细胞类型列
    cell_type_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster", 
                          colnames(seurat_obj@meta.data), ignore.case = TRUE)
    
    if (length(cell_type_cols) > 0) {
      cell_type_col <- colnames(seurat_obj@meta.data)[cell_type_cols[1]]
      cat("找到细胞类型列:", cell_type_col, "\n")
      
      # 绘制细胞类型UMAP
      cat("绘制细胞类型UMAP...\n")
      p2 <- DimPlot(seurat_obj, reduction = "umap", group.by = cell_type_col, label = TRUE) +
        ggtitle("细胞类型UMAP图")
      ggsave("细胞类型UMAP图.png", p2, width = 12, height = 10, dpi = 300)
      ggsave("细胞类型UMAP图.pdf", p2, width = 12, height = 10)
    } else {
      cat("未找到细胞类型列\n")
    }
    
    cat("完成！\n")
    
  } else {
    cat("UMAP不存在，需要计算...\n")
    
    # 快速计算UMAP（使用较少的PCs）
    seurat_obj <- NormalizeData(seurat_obj)
    seurat_obj <- FindVariableFeatures(seurat_obj)
    seurat_obj <- ScaleData(seurat_obj)
    seurat_obj <- RunPCA(seurat_obj, npcs = 20)
    seurat_obj <- RunUMAP(seurat_obj, dims = 1:15)
    
    # 绘制
    p1 <- DimPlot(seurat_obj, reduction = "umap", group.by = "orig.ident") + ggtitle("样本UMAP图")
    ggsave("样本UMAP图.png", p1, width = 10, height = 8)
    
    cell_type_cols <- grep("cell.type|cell_type|CellType", colnames(seurat_obj@meta.data), ignore.case = TRUE)
    if (length(cell_type_cols) > 0) {
      p2 <- DimPlot(seurat_obj, reduction = "umap", group.by = colnames(seurat_obj@meta.data)[cell_type_cols[1]]) + 
        ggtitle("细胞类型UMAP图")
      ggsave("细胞类型UMAP图.png", p2, width = 12, height = 10)
    }
    
    cat("完成！\n")
  }
} else {
  cat("数据不是Seurat对象\n")
}