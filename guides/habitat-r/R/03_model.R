# 03_model.R
# Habitat suitability with Maxent (package maxnet), tuned and
# evaluated with ENMeval. With about 20-25 records per species,
# models stay simple: linear (L) and quadratic (Q) features,
# and leave-one-out (jackknife) evaluation.

library(terra)
library(ENMeval)
library(maxnet)

set.seed(2026)
env <- rast("data/work/predictors.tif")
species <- c("snow_leopard", "brown_bear")

# Background: random cells of the study area, the environment
# available to the species. (The area has fewer than 5,000
# cells at this resolution, so all cells are used.)
bg <- spatSample(env, 5000, "random", na.rm = TRUE,
                 xy = TRUE, values = FALSE)
colnames(bg) <- c("longitude", "latitude")

tuning <- list(fc = c("L", "LQ"), rm = 1:4)
keep <- c("tune.args", "auc.train", "auc.val.avg",
          "or.10p.avg", "AICc", "delta.AICc", "ncoef")
results <- list()
models <- list()

for (s in species) {
  f <- file.path("data/work", paste0("occ_", s, "_clean.csv"))
  occ <- read.csv(f)[, c("decimalLongitude",
                         "decimalLatitude")]
  colnames(occ) <- c("longitude", "latitude")

  e <- ENMevaluate(occs = occ, envs = env, bg = bg,
                   algorithm = "maxnet",
                   partitions = "jackknife",
                   tune.args = tuning, quiet = TRUE)

  tab <- eval.results(e)
  best <- tab[which.min(tab$AICc), ]  # lowest AICc
  results[[s]] <- data.frame(species = s,
                             n_records = nrow(occ),
                             tab[, keep])

  m <- eval.models(e)[[as.character(best$tune.args)]]
  p <- predict(env, m, type = "cloglog", na.rm = TRUE)
  names(p) <- s

  # Threshold: suitability exceeded by 90% of the records
  # (10th-percentile training presence).
  thr <- quantile(extract(p, occ)[, 2], 0.10, na.rm = TRUE)
  models[[s]] <- list(model = m, best = best, occ = occ,
                      threshold = unname(thr))
  f <- file.path("data/work", paste0("suitability_", s, ".tif"))
  writeRaster(p, f, overwrite = TRUE)
}

sel <- do.call(rbind, results)
write.csv(sel, "outputs/tables/model_selection.csv",
          row.names = FALSE)
saveRDS(models, "data/work/models.rds")
sel[sel$delta.AICc == 0, ]
