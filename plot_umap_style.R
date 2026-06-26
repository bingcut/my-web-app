#' 根据UMAP图样式修改的代码

# 设置工作目录
work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

# 加载必要的包
library(ggplot2)
library(Seurat)

# 读取数据
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")

# ========== 按 orig.ident 着色（样本注释）并保存为 PDF ==========
# 添加标签和椭圆，匹配图中样式
p1 <- DimPlot(data, reduction = "umap", group.by = "orig.ident", 
              label = TRUE,        # 显示标签
              repel = TRUE,        # 标签不重叠
              label.size = 4,      # 标签大小
              ellipse = TRUE,      # 添加椭圆包围
              ellipse.width = 0.5, # 椭圆线条宽度
              point.size = 0.5) +  # 点大小
  ggtitle("UMAP colored by orig.ident") + 
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),  # 标题居中、加粗
    panel.background = element_rect(fill = "white"),                    # 白色背景
    panel.grid = element_blank(),                                       # 移除网格线
    axis.title = element_text(size = 12),                               # 坐标轴标题大小
    axis.text = element_text(size = 10),                                # 坐标轴文字大小
    legend.position = "right",                                          # 图例位置
    legend.text = element_text(size = 10)                               # 图例文字大小
  )

# 保存 p1 为 PDF
ggsave("UMAP_orig_ident.pdf", plot = p1, width = 7, height = 6, device = "pdf")
cat("✓ UMAP_orig_ident.pdf 已保存\n")

# ========== 按 cell_type 着色（细胞注释）并保存为 PDF ==========
# 注意：根据图中样式，使用 seurat_clusters（图中显示 C1, C2, C3...）
# 如果数据中有 cell_type 列，请取消下面注释并注释掉 seurat_clusters 行
# p2 <- DimPlot(data, reduction = "umap", group.by = "cell_type", 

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
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),  # 标题居中、加粗
    panel.background = element_rect(fill = "white"),                    # 白色背景
    panel.grid = element_blank(),                                       # 移除网格线
    axis.title = element_text(size = 12),                               # 坐标轴标题大小
    axis.text = element_text(size = 10),                                # 坐标轴文字大小
    legend.position = "right",                                          # 图例位置
    legend.text = element_text(size = 10)                               # 图例文字大小
  )

# 保存 p2 为 PDF
ggsave("UMAP_cell_type.pdf", plot = p2, width = 7, height = 6, device = "pdf")
cat("✓ UMAP_cell_type.pdf 已保存\n")

# （可选）若需要在 R 界面显示，可取消下面注释
# print(p1)
# print(p2)

cat("\n完成！两个UMAP图已保存为PDF格式\n")