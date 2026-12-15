# Run from the repository root. Figures read exported analysis data only.
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr)})
root <- file.path('lizi_revision')
out <- file.path(root, 'outputs')
fig <- file.path(root, 'figures')
dir.create(fig, showWarnings = FALSE)
writeLines(c(capture.output(sessionInfo()), paste('rmarkdown', packageVersion('rmarkdown'))),
           file.path(out, 'r_environment.txt'))
theme_set(theme_minimal(base_size=11) + theme(panel.grid.minor=element_blank(),
          plot.title=element_text(face='bold', size=12), legend.position='bottom'))
palette <- c(admission='#16697A', diagnosis_sensitivity='#D48A29', full_encounter='#8661A8')
set_labels <- c(admission='Admission oriented', diagnosis_sensitivity='Plus diagnoses', full_encounter='Full encounter')
model_labels <- c(custom_l1='Custom L1 Poisson', sklearn_l2='Package L2 Poisson', random_forest='Random forest')
save_plot <- function(p,name,w=7,h=4) {
  ggsave(file.path(fig,paste0(name,'.png')),p,width=w,height=h,dpi=300,bg='white')
  ggsave(file.path(fig,paste0(name,'.pdf')),p,width=w,height=h,device='pdf')
}
los <- read.csv(file.path(out,'los_distribution.csv'))
p <- ggplot(los,aes(days,n/1000))+geom_col(fill='#16697A',width=.8)+
  scale_x_continuous(breaks=1:14)+labs(x='Hospital stay in days',y='Encounters in thousands',
  title='Source cohort includes stays of 1 to 14 days')
save_plot(p,'los_distribution',6.7,2.65)
m <- read.csv(file.path(out,'model_metrics.csv'))
main <- m %>% filter(!grepl('baseline',model)) %>%
  mutate(model=factor(model,levels=names(model_labels)),feature_set=factor(feature_set,levels=names(set_labels)))
median_mae <- m$mae[m$model=='median_baseline'][1]
p <- ggplot(main,aes(model,mae,color=feature_set,group=feature_set))+
  geom_hline(yintercept=median_mae,linetype='dashed',color='grey45')+
  geom_point(position=position_dodge(width=.55),size=2.6)+
  geom_errorbar(aes(ymin=mae_ci_low,ymax=mae_ci_high),position=position_dodge(width=.55),width=.15)+
  scale_x_discrete(labels=model_labels)+scale_color_manual(values=palette,labels=set_labels)+
  labs(x=NULL,y='Test MAE in days',color=NULL,title='Feature availability changes predictive performance',
       caption='95% patient-cluster bootstrap intervals; dashed line is the training-median baseline')+
  theme(axis.text.x=element_text(size=10),plot.caption=element_text(size=8))
save_plot(p,'model_mae',7,3.5)
h <- read.csv(file.path(out,'solver_history.csv'))
h$feature_set <- factor(h$feature_set,levels=names(set_labels))
p <- ggplot(h,aes(iteration,kkt_residual,color=feature_set))+
  geom_line(linewidth=.65)+geom_hline(yintercept=1e-4,linetype='dashed',color='grey50')+
  scale_y_log10()+scale_color_manual(values=palette,labels=set_labels)+
  labs(x='Iteration',y='Maximum KKT residual',color=NULL,title='Custom solver convergence',
       caption='Dashed line: the 0.0001 stopping threshold')
save_plot(p,'solver_convergence',6.7,3.4)
e <- read.csv(file.path(out,'error_by_los.csv')) %>% filter(model=='random_forest')
e$feature_set <- factor(e$feature_set,levels=names(set_labels))
p <- ggplot(e,aes(days,mae,color=feature_set))+geom_line(linewidth=.8)+geom_point(size=1.7)+
  scale_x_continuous(breaks=1:14)+scale_color_manual(values=palette,labels=set_labels)+
  labs(x='Actual hospital stay in days',y='Mean absolute error in days',color=NULL,
       title='Random forest error by actual length of stay')
save_plot(p,'error_by_los',6.7,3.5)
runtime_path <- file.path(out,'runtime_scaling.csv')
if(file.exists(runtime_path)) {
  r <- read.csv(runtime_path) %>% group_by(n_encounters,model) %>%
    summarise(median_seconds=median(fit_seconds),low=min(fit_seconds),high=max(fit_seconds),.groups='drop')
  write.csv(r,file.path(out,'runtime_scaling_summary.csv'),row.names=FALSE)
  p <- ggplot(r,aes(n_encounters,median_seconds,color=model))+
    geom_line(linewidth=.7)+geom_point(size=2)+geom_errorbar(aes(ymin=low,ymax=high),width=1200)+
    scale_x_continuous(breaks=c(1000,10000,25000,50000),labels=c('1k','10k','25k','50k'))+
    scale_y_log10()+scale_color_manual(values=c(custom_l1='#16697A',sklearn_l2='#D48A29',random_forest='#8661A8'),labels=model_labels)+
    labs(x='Training encounters',y='Fit time in seconds on log scale',color=NULL,
         title='Fit time as sample size increases',caption='Median and range of three fits; fixed design matrix; preprocessing and tuning excluded')
  save_plot(p,'runtime_scaling',6.7,3.6)
}
importance_path <- file.path(out,'permutation_importance.csv')
if(file.exists(importance_path)) {
  imp <- read.csv(importance_path) %>% group_by(variable) %>%
    summarise(mean_increase=mean(mae_increase),low=min(mae_increase),high=max(mae_increase),.groups='drop') %>%
    arrange(desc(mean_increase))
  write.csv(imp,file.path(out,'permutation_importance_summary.csv'),row.names=FALSE)
  p <- ggplot(imp,aes(reorder(gsub('_',' ',variable),mean_increase),mean_increase))+
    geom_col(fill='#16697A',width=.65)+geom_errorbar(aes(ymin=low,ymax=high),width=.2)+coord_flip()+
    labs(x=NULL,y='Increase in test MAE after permutation in days',
         title='Exploratory admission variable importance',caption='Random forest; mean and range of three permutations; associations are not causal effects')
  save_plot(p,'permutation_importance',7,4.1)
}
cat('Saved all available ggplot2 figures and figure summaries.\n')
