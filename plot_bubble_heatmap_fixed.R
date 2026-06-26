#' 气泡图和热图绘制脚本 - 使用数据中的实际基因

# 设置工作目录
work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

# 加载必要的包
library(ggplot2)
library(Seurat)
library(pheatmap)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# 获取数据中的基因列表
all_genes <- rownames(data)
cat(sprintf("数据中共有 %d 个基因\n", length(all_genes)))

# ========== 1. 气泡图绘制（匹配图中样式） ==========

cat("查找marker基因...\n")
# 尝试查找常见的细胞类型marker基因
common_markers <- c("ACTB", "GAPDH", "PTPRC", "EPCAM", "COL1A1", "CD3D", "CD4", "CD8A", "FOXP3", "CD19", "CD14", "CSF1R", "PECAM1", "VWF", "CDH5")
available_markers <- common_markers[common_markers %in% all_genes]
cat(sprintf("找到 %d 个可用的marker基因: %s\n", length(available_markers), paste(available_markers, collapse = ", ")))

# 使用可用的marker基因
genes_to_plot <- if (length(available_markers) > 0) available_markers else head(all_genes, 10)

# 绘制气泡图 - 匹配图c的样式
cat("绘制气泡图...\n")
p7 <- DotPlot(
  data,
  features = genes_to_plot,
  group.by = "seurat_clusters",
  cols = c("blue", "red"),        # 颜色梯度：蓝→红
  dot.scale = 8
) +
  theme_bw() +
  scale_x_discrete(expand = expansion(mult = c(0.05, 0.05))) +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1, size = 10, color = "black"),
    axis.text.y = element_text(size = 10, color = "black"),
    axis.title = element_blank(),
    panel.grid = element_blank(),
    panel.border = element_rect(linewidth = 1, color = "black"),
    legend.position = "right"
  ) +
  labs(title = "Gene Expression Bubble Plot") +
  theme(plot.title = element_text(hjust = 0.5, face = "bold", size = 14))

# 保存气泡图
pdf(file.path(work_dir, "Marker_genes_dotplot.pdf"), width = max(8, length(genes_to_plot) * 0.6), height = 6)
print(p7)
dev.off()
cat("✓ Marker_genes_dotplot.pdf 已保存\n")

# ========== 2. 获取并使用top marker基因 ==========

cat("查找top marker基因...\n")
markers <- FindAllMarkers(data, only.pos = TRUE, min.pct = 0.25, logfc.threshold = 0.25)
top_markers <- markers %>% group_by(cluster) %>% top_n(n = 3, wt = avg_log2FC)
top_marker_genes <- unique(top_markers$gene)[1:min(20, length(unique(top_markers$gene)))]
cat(sprintf("找到 %d 个top marker基因\n", length(top_marker_genes)))

# 使用top marker基因绘制气泡图
cat("绘制top marker气泡图...\n")
p8 <- DotPlot(
  data,
  features = top_marker_genes,
  group.by = "seurat_clusters",
  cols = c("blue", "red"),
  dot.scale = 8
) +
  theme_bw() +
  scale_x_discrete(expand = expansion(mult = c(0.05, 0.05))) +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1, size = 8, color = "black"),
    axis.text.y = element_text(size = 10, color = "black"),
    axis.title = element_blank(),
    panel.grid = element_blank(),
    panel.border = element_rect(linewidth = 1, color = "black"),
    legend.position = "right"
  ) +
  labs(title = "Top Marker Genes Bubble Plot") +
  theme(plot.title = element_text(hjust = 0.5, face = "bold", size = 14))

pdf(file.path(work_dir, "Top_marker_genes_dotplot.pdf"), width = max(10, length(top_marker_genes) * 0.5), height = 8)
print(p8)
dev.off()
cat("✓ Top_marker_genes_dotplot.pdf 已保存\n")

# ========== 3. Marker基因热图绘制 ==========

cat("绘制热图...\n")
# 获取top marker基因的表达矩阵
expr_matrix <- as.matrix(GetAssayData(data, assay = "RNA", slot = "data"))[top_marker_genes, ]

# 按细胞类型分组求平均表达
cell_types <- data$seurat_clusters
mean_expr <- t(apply(expr_matrix, 1, function(x) {
  tapply(x, cell_types, mean)
}))

# 绘制热图
pdf(file.path(work_dir, "Marker_genes_heatmap.pdf"), width = 10, height = 8)
pheatmap(
  mean_expr,
  scale = "row",
  clustering_distance_rows = "euclidean",
  clustering_distance_cols = "euclidean",
  clustering_method = "ward.D2",
  col = colorRampPalette(c("blue", "white", "red"))(100),
  border_color = "gray",
  fontsize_row = 10,
  fontsize_col = 10,
  show_rownames = TRUE,
  show_colnames = TRUE,
  treeheight_row = 20,
  treeheight_col = 20,
  main = "Marker Gene Expression Heatmap"
)
dev.off()
cat("✓ Marker_genes_heatmap.pdf 已保存\n")

cat("\n完成！\n")