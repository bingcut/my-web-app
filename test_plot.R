# 简单测试脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

cat("Starting...\n")

library(ggplot2)
library(Seurat)

cat("Reading data...\n")
data <- readRDS("GSE273875_LTP_NIP_label_240622_uncompressed.rds")
cat("Data read successfully\n")

# 简单测试：绘制一个简单的ggplot图
cat("Creating test plot...\n")
p <- ggplot(data.frame(x=1:10, y=1:10), aes(x, y)) + geom_point()
pdf("test.pdf")
print(p)
dev.off()
cat("Test plot saved\n")

# 尝试气泡图
cat("Creating bubble plot...\n")
genes <- head(rownames(data), 5)
tryCatch({
  p_bubble <- DotPlot(data, features = genes, group.by = "seurat_clusters", cols = c("blue", "red"))
  pdf("Bubble_plot.pdf", width = 8, height = 6)
  print(p_bubble)
  dev.off()
  cat("Bubble_plot.pdf saved\n")
}, error = function(e) {
  cat("Error creating bubble plot:", e$message, "\n")
})

cat("Done!\n")