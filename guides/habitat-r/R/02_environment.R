# 02_environment.R
# Predictors: WorldClim 2.1 bioclimatic variables and elevation
# at 10 arc-minutes (about 18 km), which matches the precision
# of the records (about 30 km). Correlated variables removed.

library(terra)
library(geodata)  # downloads WorldClim, elevation, boundaries

bbox <- ext(66, 82, 30, 38.5)
wc <- "data/raw/worldclim"
dir.create(wc, recursive = TRUE, showWarnings = FALSE)

bio  <- worldclim_global(var = "bio", res = 10, path = wc)
elev <- elevation_global(res = 10, path = wc)
names(bio)  <- paste0("bio", 1:19)
names(elev) <- "elevation"
env <- crop(c(bio, elev), bbox)

# Candidates with a clear reading for mountain carnivores:
#   bio1  annual mean temperature (degrees C)
#   bio4  temperature seasonality (SD x 100)
#   bio10 mean temperature of the warmest quarter
#   bio12 annual precipitation (mm)
#   bio15 precipitation seasonality (CV)
#   elevation (m)
vars <- c("bio1", "bio4", "bio10", "bio12", "bio15",
          "elevation")
cand <- env[[vars]]

# Pearson correlation over the study area.
r <- layerCor(cand, "pearson", na.rm = TRUE)$correlation
r <- round(r, 2)
write.csv(r, "outputs/tables/predictor_correlation.csv")
r

# Keep one of each pair with |r| > 0.7:
#   bio10, elevation: |r| >= 0.98 with bio1 -> dropped
#   bio4: r = -0.74 with bio12 -> dropped
keep <- c("bio1", "bio12", "bio15")
writeRaster(cand[[keep]], "data/work/predictors.tif",
            overwrite = TRUE)
writeRaster(env[["elevation"]], "data/work/elevation.tif",
            overwrite = TRUE)
