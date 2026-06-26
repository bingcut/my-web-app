# 简化版气泡图和热图脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

library(ggplot2)
library(Seurat)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# 获取一些基因用于绘图
all_genes <- rownames(data)
genes_to_plot <- head(all_genes, 8)  # 取前8个基因

# 气泡图
cat("绘制气泡图...\n")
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

pdf("Bubble_plot.pdf", width = 8, height = 6)
print(p_bubble)
dev.off()
cat("Bubble_plot.pdf saved\n")

# 热图（使用DoHeatmap）
cat("绘制热图...\n")
p_heatmap <- DoHeatmap(data, features = genes_to_plot, group.by = "seurat_clusters",
                       size = 3) +
  scale_fill_gradientn(colors = c("blue", "white", "red")) +
  theme(axis.text.y = element_text(size = 8))

pdf("Heatmap.pdf", width = 10, height = 8)
print(p_heatmap)
dev.off()
cat("Heatmap.pdf saved\n")

cat("Done!\n")