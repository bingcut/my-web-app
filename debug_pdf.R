# UMAP绘图脚本 - 带调试信息

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

cat(sprintf("工作目录: %s\n", getwd()))

library(ggplot2)
library(Seurat)

# 读取数据
cat("读取数据...\n")
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")
cat(sprintf("数据读取成功，细胞数: %d\n", ncol(data)))

# 绘制orig.ident UMAP
cat("绘制orig.ident UMAP...\n")
p1 <- DimPlot(data, reduction = "umap", group.by = "orig.ident", 
              label = TRUE, repel = TRUE, ellipse = TRUE) +
  ggtitle("UMAP colored by orig.ident") +
  theme(plot.title = element_text(hjust = 0.5))

# 保存为PDF
pdf_path1 <- file.path(work_dir, "UMAP_orig_ident.pdf")
cat(sprintf("保存到: %s\n", pdf_path1))
pdf(pdf_path1, width = 7, height = 6)
print(p1)
dev.off()
cat("PDF 1 保存成功\n")

# 绘制cell_type UMAP
cat("绘制cell_type UMAP...\n")
p2 <- DimPlot(data, reduction = "umap", group.by = "seurat_clusters",
              label = TRUE, repel = TRUE, ellipse = TRUE) +
  ggtitle("UMAP colored by cell_type") +
  theme(plot.title = element_text(hjust = 0.5))

# 保存为PDF
pdf_path2 <- file.path(work_dir, "UMAP_cell_type.pdf")
cat(sprintf("保存到: %s\n", pdf_path2))
pdf(pdf_path2, width = 7, height = 6)
print(p2)
dev.off()
cat("PDF 2 保存成功\n")

cat("完成!\n")