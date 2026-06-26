#' 根据UMAP图样式修改的代码 - 修复PDF保存

# 设置工作目录
work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

# 加载必要的包
library(ggplot2)
library(Seurat)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# ========== 按 orig.ident 着色（样本注释）并保存为 PDF ==========
cat("绘制 orig.ident UMAP...\n")
p1 <- DimPlot(data, reduction = "umap", group.by = "orig.ident", 
              label = TRUE,        # 显示标签
              repel = TRUE,        # 标签不重叠
              label.size = 4,      # 标签大小
              ellipse = TRUE,      # 添加椭圆包围
              ellipse.width = 0.5, # 椭圆线条宽度
              point.size = 0.5) +  # 点大小
  ggtitle("UMAP colored by orig.ident") + 
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    panel.background = element_rect(fill = "white"),
    panel.grid = element_blank(),
    axis.title = element_text(size = 12),
    axis.text = element_text(size = 10),
    legend.position = "right",
    legend.text = element_text(size = 10)
  )

# 保存 p1 为 PDF（使用完整路径）
pdf_path1 <- file.path(work_dir, "UMAP_orig_ident.pdf")
ggsave(pdf_path1, plot = p1, width = 7, height = 6, device = "pdf")
cat(sprintf("✓ %s 已保存\n", pdf_path1))

# ========== 按 cell_type 着色（细胞注释）并保存为 PDF ==========
cat("绘制 cell_type UMAP...\n")
# 使用 seurat_clusters（匹配图中的 C1-C7 等标签）
p2 <- DimPlot(data, reduction = "umap", group.by = "seurat_clusters",
              label = TRUE,        # 显示标签（如 C1, C2, C3...）
              repel = TRUE,        # 标签自动避开
              label.size = 4,      # 标签大小
              ellipse = TRUE,      # 添加椭圆包围（匹配图中虚线椭圆）
              ellipse.width = 0.5, # 椭圆线条宽度
              point.size = 0.5) +  # 点大小
  ggtitle("UMAP colored by cell_type") + 
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    panel.background = element_rect(fill = "white"),
    panel.grid = element_blank(),
    axis.title = element_text(size = 12),
    axis.text = element_text(size = 10),
    legend.position = "right",
    legend.text = element_text(size = 10)
  )

# 保存 p2 为 PDF（使用完整路径）
pdf_path2 <- file.path(work_dir, "UMAP_cell_type.pdf")
ggsave(pdf_path2, plot = p2, width = 7, height = 6, device = "pdf")
cat(sprintf("✓ %s 已保存\n", pdf_path2))

cat("\n完成！两个UMAP图已保存为PDF格式\n")