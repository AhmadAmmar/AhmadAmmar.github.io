# 02_environment.R -- predictors: WorldClim 2.1 bioclimatic variables and elevation at 10 arc-minutes (~18 km),
# matching the precision of the occurrence records (~30 km), cropped to the study area; correlated variables removed.
# Outputs: data/work/predictors.tif, outputs/tables/predictor_correlation.csv

library(terra)
library(geodata)   # downloads WorldClim, elevation and boundaries; caches files in the given path

bbox <- ext(66, 82, 30, 38.5)
dir.create("data/raw/worldclim", recursive = TRUE, showWarnings = FALSE)

bio  <- worldclim_global(var = "bio", res = 10, path = "data/raw/worldclim")     # 19 layers, about 50 MB
elev <- elevation_global(res = 10, path = "data/raw/worldclim")
names(bio) <- paste0("bio", 1:19)
names(elev) <- "elevation"
env <- crop(c(bio, elev), bbox)

# Candidate predictors with a clear ecological reading for high-mountain carnivores:
#   bio1  annual mean temperature (degC)       bio4  temperature seasonality (sd x 100)
#   bio12 annual precipitation (mm)            bio15 precipitation seasonality (CV)
#   bio10 mean temperature of warmest quarter  elevation (m)
cand <- env[[c("bio1", "bio4", "bio10", "bio12", "bio15", "elevation")]]

# Pairwise Pearson correlation over the study area; drop one of each pair with |r| > 0.7.
r <- layerCor(cand, "pearson", na.rm = TRUE)$correlation
write.csv(round(r, 2), "outputs/tables/predictor_correlation.csv")
print(round(r, 2))

keep <- c("bio1", "bio12", "bio15")   # bio4 dropped: r = -0.74 with bio12; elevation and bio10 dropped: |r| >= 0.98 with bio1
keep <- keep[keep %in% names(cand)]
hi <- which(abs(r[keep, keep]) > 0.7 & upper.tri(r[keep, keep]), arr.ind = TRUE)
if (nrow(hi)) print(hi) else cat("No pair among", paste(keep, collapse = ", "), "exceeds |r| = 0.7\n")
writeRaster(cand[[keep]], "data/work/predictors.tif", overwrite = TRUE)
writeRaster(env[["elevation"]], "data/work/elevation.tif", overwrite = TRUE)
