# 03_model.R -- habitat suitability with Maxent (maxnet), tuned and evaluated with ENMeval.
# Small samples (about 20-25 thinned records per species) call for simple models: linear and quadratic features
# only, and leave-one-out (jackknife) evaluation.
# Outputs: outputs/tables/model_selection.csv, data/work/suitability_<species>.tif, data/work/models.rds

library(terra)
library(ENMeval)
library(maxnet)

set.seed(2026)
env <- rast("data/work/predictors.tif")
species <- c("snow_leopard", "brown_bear")

# Background: 5,000 random cells of the study area, the "available" environment against which presences are compared.
bg <- spatSample(env, 5000, "random", na.rm = TRUE, xy = TRUE, values = FALSE)
colnames(bg) <- c("longitude", "latitude")

results <- list(); models <- list(); preds <- list()
for (s in species) {
  occ <- read.csv(file.path("data/work", paste0("occ_", s, "_clean.csv")))[, c("decimalLongitude", "decimalLatitude")]
  colnames(occ) <- c("longitude", "latitude")
  e <- ENMevaluate(occs = occ, envs = env, bg = bg, algorithm = "maxnet", partitions = "jackknife",
                   tune.args = list(fc = c("L", "LQ"), rm = c(1, 2, 3, 4)), quiet = TRUE)
  tab <- eval.results(e)
  best <- tab[which.min(tab$AICc), ]                 # lowest AICc: fit penalised for complexity
  results[[s]] <- data.frame(species = s, n_records = nrow(occ), tab[, c("tune.args", "auc.train", "auc.val.avg",
                             "or.10p.avg", "cbi.val.avg", "AICc", "delta.AICc", "ncoef")])
  m <- eval.models(e)[[as.character(best$tune.args)]]
  models[[s]] <- list(model = m, best = best, occ = occ)
  p <- predict(env, m, type = "cloglog", na.rm = TRUE)
  names(p) <- s
  # Threshold: the suitability exceeded by 90% of the training records (10th-percentile training presence).
  occ_vals <- extract(p, occ)[, 2]
  thr <- quantile(occ_vals, 0.10, na.rm = TRUE)
  models[[s]]$threshold <- unname(thr)
  writeRaster(p, file.path("data/work", paste0("suitability_", s, ".tif")), overwrite = TRUE)
  preds[[s]] <- p
  cat(s, ": best", as.character(best$tune.args), " AUC(val) =", round(best$auc.val.avg, 3),
      " omission(10p) =", round(best$or.10p.avg, 3), " threshold =", round(thr, 3), "\n")
}
sel <- do.call(rbind, results)
write.csv(sel, "outputs/tables/model_selection.csv", row.names = FALSE)
saveRDS(models, "data/work/models.rds")
