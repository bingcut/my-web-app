# 简化版UMAP绘图脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

library(ggplot2)
library(Seurat)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# 绘制并保存orig.ident UMAP
p1 <- DimPlot(data, reduction = "umap", group.by = "orig.ident", 
              label = TRUE, repel = TRUE, ellipse = TRUE) +
  ggtitle("UMAP colored by orig.ident") +
  theme(plot.title = element_text(hjust = 0.5))

pdf("UMAP_orig_ident.pdf", width = 7, height = 6)
print(p1)
dev.off()
cat("UMAP_orig_ident.pdf saved\n")

# 绘制并保存cell_type UMAP
p2 <- DimPlot(data, reduction = "umap", group.by = "seurat_clusters",
              label = TRUE, repel = TRUE, ellipse = TRUE) +
  ggtitle("UMAP colored by cell_type") +
  theme(plot.title = element_text(hjust = 0.5))

pdf("UMAP_cell_type.pdf", width = 7, height = 6)
print(p2)
dev.off()
cat("UMAP_cell_type.pdf saved\n")