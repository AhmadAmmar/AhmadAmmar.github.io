# 04_results.R -- answers and publication figures: suitable area per species and country, overlap between the
# species, response curves, maps. Records are shown generalised to 1-degree cells (sensitive species).
# Outputs: outputs/tables/*.csv, outputs/figures/*.png

library(terra)
library(ggplot2)
library(tidyterra)
library(patchwork)
library(rnaturalearth)
library(sf)
library(dplyr)
library(maxnet)       # predict() for the saved maxnet models

models <- readRDS("data/work/models.rds")
env <- rast("data/work/predictors.tif")
species <- c(snow_leopard = "Snow leopard", brown_bear = "Himalayan brown bear")
suit <- rast(file.path("data/work", paste0("suitability_", names(species), ".tif")))
names(suit) <- names(species)
area <- cellSize(suit[[1]], unit = "km")            # cell area varies with latitude

# Binary maps at the 10th-percentile training-presence threshold
bin <- rast(lapply(names(species), function(s) suit[[s]] >= models[[s]]$threshold))
names(bin) <- names(species)
both <- bin[[1]] & bin[[2]]

km2 <- function(x) round(global(area * x, "sum", na.rm = TRUE)[1, 1])
totals <- data.frame(
  quantity = c("Study area", "Suitable: snow leopard", "Suitable: brown bear", "Suitable for both"),
  area_km2 = c(km2(!is.na(suit[[1]])), km2(bin[[1]]), km2(bin[[2]]), km2(both)))
totals$share_of_study_area <- round(100 * totals$area_km2 / totals$area_km2[1], 1)

# Schoener's D: niche overlap of the two continuous predictions, 0 (none) to 1 (identical)
v <- values(suit, na.rm = TRUE); p1 <- v[, 1] / sum(v[, 1]); p2 <- v[, 2] / sum(v[, 2])
schoener_D <- round(1 - 0.5 * sum(abs(p1 - p2)), 3)
write.csv(totals, "outputs/tables/suitable_area.csv", row.names = FALSE)
cat("Schoener's D =", schoener_D, "\n"); print(totals)

# Area by country
countries <- ne_countries(scale = 50, returnclass = "sf") |> st_crop(xmin = 66, xmax = 82, ymin = 30, ymax = 38.5)
cv <- vect(countries)
by_country <- do.call(rbind, lapply(names(species), function(s) {
  z <- zonal(area * bin[[s]], rasterize(cv, bin[[s]], "name"), "sum", na.rm = TRUE)
  data.frame(species = species[[s]], country = sub("^Siachen Glacier$", "Siachen Glacier (disputed)", z[, 1]), suitable_km2 = round(z[, 2]))
}))
by_country <- by_country[by_country$suitable_km2 > 0, ]
write.csv(by_country, "outputs/tables/suitable_area_by_country.csv", row.names = FALSE)
print(by_country)

# ---- Figures ----------------------------------------------------------------
theme_set(theme_minimal(base_size = 11) + theme(panel.grid = element_blank(), legend.position = "bottom"))
border <- geom_sf(data = countries, fill = NA, colour = "grey30", linewidth = 0.3, inherit.aes = FALSE)

# Fig. 1: records generalised to 1-degree cells (number of thinned records per cell)
gen <- do.call(rbind, lapply(names(species), function(s) {
  o <- models[[s]]$occ
  data.frame(species = species[[s]], lon = floor(o$longitude) + 0.5, lat = floor(o$latitude) + 0.5) |>
    count(species, lon, lat)
}))
gen$species <- factor(gen$species, levels = species)          # same panel order in every figure
f1 <- ggplot() + border + geom_tile(data = gen, aes(lon, lat, fill = n), width = 1, height = 1, alpha = 0.85) +
  facet_wrap(~species) + scale_fill_viridis_c("Records per 1° cell", option = "cividis") +
  coord_sf(xlim = c(66, 82), ylim = c(30, 38.5), expand = FALSE) + labs(x = NULL, y = NULL)
ggsave("outputs/figures/fig1_records_generalised.png", f1, width = 8, height = 3.6, dpi = 300)

# Fig. 2: continuous suitability
f2 <- ggplot() + geom_spatraster(data = suit) + border + facet_wrap(~lyr, labeller = as_labeller(species)) +
  scale_fill_viridis_c("Suitability (cloglog)", option = "viridis", na.value = NA, limits = c(0, 1)) +
  coord_sf(xlim = c(66, 82), ylim = c(30, 38.5), expand = FALSE) + labs(x = NULL, y = NULL)
ggsave("outputs/figures/fig2_suitability.png", f2, width = 8, height = 3.6, dpi = 300)

# Fig. 3: overlap of binary predictions
cls <- bin[[1]] + 2 * bin[[2]]
cls <- as.factor(cls); levels(cls) <- data.frame(id = 0:3, class = c("Neither", "Snow leopard only",
                                                                      "Brown bear only", "Both"))
f3 <- ggplot() + geom_spatraster(data = cls) + border +
  scale_fill_manual("Suitable habitat", values = c("Neither" = "grey92", "Snow leopard only" = "#0072B2",
                    "Brown bear only" = "#E69F00", "Both" = "#000000"), na.value = NA, na.translate = FALSE) +
  coord_sf(xlim = c(66, 82), ylim = c(30, 38.5), expand = FALSE) + labs(x = NULL, y = NULL)
ggsave("outputs/figures/fig3_overlap.png", f3, width = 6, height = 4.2, dpi = 300)

# Fig. 4: response curves (each predictor varied, others at their median)
med <- apply(values(env, na.rm = TRUE), 2, median)   # terra::global offers no median
lab <- c(bio1 = "Annual mean temperature (°C)", bio12 = "Annual precipitation (mm)",
         bio15 = "Precipitation seasonality (CV)")
rc <- do.call(rbind, lapply(names(species), function(s) do.call(rbind, lapply(names(env), function(v) {
  rng <- minmax(env[[v]]); x <- seq(rng[1, 1], rng[2, 1], length.out = 100)
  nd <- as.data.frame(t(replicate(100, med))); nd[[v]] <- x
  data.frame(species = species[[s]], variable = lab[[v]], x = x,
             y = as.numeric(predict(models[[s]]$model, nd, type = "cloglog")))
}))))
rc$species <- factor(rc$species, levels = species)
f4 <- ggplot(rc, aes(x, y, colour = species)) + geom_line(linewidth = 0.9) +
  facet_wrap(~variable, scales = "free_x") + scale_colour_manual(NULL, values = c("Snow leopard" = "#0072B2", "Himalayan brown bear" = "#E69F00")) +
  labs(x = NULL, y = "Predicted suitability")
ggsave("outputs/figures/fig4_response_curves.png", f4, width = 8, height = 3.2, dpi = 300)
cat("figures written\n")
