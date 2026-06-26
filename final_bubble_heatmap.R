# 气泡图和热图绘制脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

cat("加载包...\n")
library(ggplot2)
library(Seurat)

cat("读取数据...\n")
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")
cat(sprintf("数据读取成功，细胞数: %d\n", ncol(data)))

# 获取一些基因用于绘图
all_genes <- rownames(data)
genes_to_plot <- head(all_genes, 10)
cat(sprintf("使用基因: %s\n", paste(genes_to_plot, collapse = ", ")))

# ========== 气泡图 ==========
cat("\n绘制气泡图...\n")
p_bubble <- DotPlot(data, features = genes_to_plot, group.by = "seurat_clusters",
                    cols = c("blue", "red"), dot.scale = 6) +
  theme_bw() +
  scale_x_discrete(expand = expansion(mult = c(0.05, 0.05))) +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1, size = 10),
    axis.text.y = element_text(size = 10),
    axis.title = element_blank(),
    panel.grid = element_blank(),
    panel.border = element_rect(linewidth = 1)
  ) +
  labs(title = "Gene Expression Bubble Plot") +
  theme(plot.title = element_text(hjust = 0.5, face = "bold"))

pdf("Marker_genes_dotplot.pdf", width = 8, height = 6)
print(p_bubble)
dev.off()
cat("✓ Marker_genes_dotplot.pdf 已保存\n")

# ========== 热图 ==========
cat("\n绘制热图...\n")
p_heatmap <- DoHeatmap(data, features = genes_to_plot, group.by = "seurat_clusters",
                       size = 3) +
  scale_fill_gradientn(colors = c("blue", "white", "red")) +
  theme(axis.text.y = element_text(size = 8))

pdf("Marker_genes_heatmap.pdf", width = 10, height = 8)
print(p_heatmap)
dev.off()
cat("✓ Marker_genes_heatmap.pdf 已保存\n")

cat("\n完成！\n")