#' 气泡图和热图绘制脚本

# 设置工作目录
work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

# 加载必要的包
library(ggplot2)
library(Seurat)
library(pheatmap)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# ========== 1. 气泡图绘制（匹配图中样式） ==========

# 定义要绘制的marker基因（根据图c中的基因名称）
genes_to_plot <- c("Fn1", "Itgb1", "Col1a1", "Col3a1", "Col4a1", "Col4a2", 
                   "Fn1", "Spp1", "Cdh5", "Pecam1", "Vwf", "Cd34")

# 绘制气泡图 - 匹配图c的样式
cat("绘制气泡图...\n")
p7 <- DotPlot(
  data,
  features = genes_to_plot,
  group.by = "seurat_clusters",  # 使用seurat_clusters作为细胞类型
  cols = c("blue", "red"),        # 颜色梯度：蓝→红（低→高表达），匹配图c
  dot.scale = 8                   # 增大气泡尺寸
) +
  theme_bw() +
  # 修改点1：缩小横轴两侧空白，减小细胞类型之间的间距
  scale_x_discrete(expand = expansion(mult = c(0.05, 0.05))) +
  # 修改点2：基因名称竖排（旋转45度），并调整文本对齐
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1, size = 10, color = "black"),
    axis.text.y = element_text(size = 10, color = "black"),  # 细胞类型标签
    axis.title = element_blank(),
    panel.grid = element_blank(),
    panel.border = element_rect(linewidth = 1, color = "black"),
    legend.position = "right",
    legend.text = element_text(size = 8),
    legend.title = element_text(size = 10, face = "bold")
  ) +
  labs(title = "Gene Expression Bubble Plot") +
  theme(plot.title = element_text(hjust = 0.5, face = "bold", size = 14)) +
  # 调整颜色渐变，匹配图c（蓝→红）
  scale_color_gradient(low = "blue", high = "red")

# 调整PDF尺寸
width_plot <- max(8, length(genes_to_plot) * 0.6)  # 根据基因数量调整宽度
height_plot <- max(6, length(unique(data$seurat_clusters)) * 0.5)  # 根据细胞类型数量调整高度

# 保存气泡图
ggsave("Marker_genes_dotplot.pdf", plot = p7, width = width_plot, height = height_plot, device = "pdf", dpi = 300)
cat("✓ Marker_genes_dotplot.pdf 已保存\n")

# ========== 2. Marker基因热图绘制 ==========

cat("绘制热图...\n")

# 获取marker基因的表达矩阵
marker_genes <- unique(genes_to_plot)
expr_matrix <- as.matrix(GetAssayData(data, assay = "RNA", slot = "data"))[marker_genes, ]

# 按细胞类型分组求平均表达
cell_types <- data$seurat_clusters
mean_expr <- t(apply(expr_matrix, 1, function(x) {
  tapply(x, cell_types, mean)
}))

# 绘制热图
pdf("Marker_genes_heatmap.pdf", width = 10, height = 8)
pheatmap(
  mean_expr,
  scale = "row",                    # 按行标准化
  clustering_distance_rows = "euclidean",
  clustering_distance_cols = "euclidean",
  clustering_method = "ward.D2",
  col = colorRampPalette(c("blue", "white", "red"))(100),  # 蓝-白-红配色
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

# ========== 3. 可选：按细胞类型分组的热图（每行一个细胞类型） ==========

# 获取每个细胞类型的top marker基因
cat("获取top marker基因...\n")
markers <- FindAllMarkers(data, only.pos = TRUE, min.pct = 0.25, logfc.threshold = 0.25)
top_markers <- markers %>% group_by(cluster) %>% top_n(n = 5, wt = avg_log2FC)

# 获取top marker基因的表达矩阵
top_marker_genes <- unique(top_markers$gene)[1:30]  # 取前30个marker基因
top_expr_matrix <- as.matrix(GetAssayData(data, assay = "RNA", slot = "data"))[top_marker_genes, ]

# 按细胞类型排序
cell_order <- names(sort(table(cell_types)))
top_expr_matrix <- top_expr_matrix[, order(match(cell_types, cell_order))]

# 绘制带细胞类型注释的热图
pdf("Marker_genes_heatmap_with_annotation.pdf", width = 12, height = 10)
pheatmap(
  top_expr_matrix,
  scale = "row",
  clustering_distance_rows = "euclidean",
  clustering_distance_cols = "euclidean",
  clustering_method = "ward.D2",
  col = colorRampPalette(c("blue", "white", "red"))(100),
  border_color = NA,
  fontsize_row = 8,
  fontsize_col = 6,
  show_rownames = TRUE,
  show_colnames = FALSE,
  treeheight_row = 20,
  treeheight_col = 20,
  main = "Top Marker Genes Heatmap",
  annotation_col = data.frame(CellType = cell_types[order(match(cell_types, cell_order))]),
  annotation_colors = list(CellType = setNames(rainbow(length(unique(cell_types))), unique(cell_types))),
  gaps_col = cumsum(table(cell_types))[-length(unique(cell_types))]
)
dev.off()
cat("✓ Marker_genes_heatmap_with_annotation.pdf 已保存\n")

cat("\n完成！气泡图和热图已保存\n")