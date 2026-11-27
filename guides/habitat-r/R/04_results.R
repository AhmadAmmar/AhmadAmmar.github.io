# 04_results.R
# Answers and publication figures: suitable area per species
# and country, overlap of the two species, response curves,
# maps. Records are shown only as 1-degree cells, because the
# exact locations of these species are sensitive.

library(terra)
library(maxnet)       # predict() for the saved models
library(ggplot2)
library(tidyterra)    # ggplot2 layers for terra rasters
library(rnaturalearth)
library(sf)
library(dplyr)

models <- readRDS("data/work/models.rds")
env <- rast("data/work/predictors.tif")
species <- c(snow_leopard = "Snow leopard",
             brown_bear   = "Himalayan brown bear")
files <- file.path("data/work",
                   paste0("suitability_", names(species), ".tif"))
suit <- rast(files)
names(suit) <- names(species)
area <- cellSize(suit[[1]], unit = "km")  # varies with latitude

# Suitable / not suitable, at each species' threshold
bin <- rast(lapply(names(species), function(s) {
  suit[[s]] >= models[[s]]$threshold
}))
names(bin) <- names(species)
both <- bin[[1]] & bin[[2]]

km2 <- function(x) {
  round(global(area * x, "sum", na.rm = TRUE)[1, 1])
}
totals <- data.frame(
  quantity = c("Study area", "Suitable: snow leopard",
               "Suitable: brown bear", "Suitable for both"),
  area_km2 = c(km2(!is.na(suit[[1]])), km2(bin[[1]]),
               km2(bin[[2]]), km2(both))
)
totals$share <- round(100 * totals$area_km2 /
                        totals$area_km2[1], 1)
write.csv(totals, "outputs/tables/suitable_area.csv",
          row.names = FALSE)
totals

# Schoener's D: overlap of the two predictions,
# 0 (none) to 1 (identical)
v <- values(suit, na.rm = TRUE)
p1 <- v[, 1] / sum(v[, 1])
p2 <- v[, 2] / sum(v[, 2])
schoener_D <- round(1 - 0.5 * sum(abs(p1 - p2)), 3)
schoener_D

# Suitable area by country (Natural Earth, de facto borders)
countries <- ne_countries(scale = 50, returnclass = "sf") |>
  st_crop(xmin = 66, xmax = 82, ymin = 30, ymax = 38.5)
zones <- rasterize(vect(countries), bin[[1]], "name")
by_country <- do.call(rbind, lapply(names(species), \(s) {
  z <- zonal(area * bin[[s]], zones, "sum", na.rm = TRUE)
  data.frame(species = species[[s]],
             country = z[, 1],
             suitable_km2 = round(z[, 2]))
}))
by_country$country <- sub("^Siachen Glacier$",
                          "Siachen Glacier (disputed)",
                          by_country$country)
by_country <- by_country[by_country$suitable_km2 > 0, ]
write.csv(by_country,
          "outputs/tables/suitable_area_by_country.csv",
          row.names = FALSE)
by_country

# Figures -------------------------------------------------------
theme_set(theme_minimal(base_size = 11) +
            theme(panel.grid = element_blank(),
                  legend.position = "bottom"))
border <- geom_sf(data = countries, fill = NA,
                  colour = "grey30", linewidth = 0.3,
                  inherit.aes = FALSE)
frame <- coord_sf(xlim = c(66, 82), ylim = c(30, 38.5),
                  expand = FALSE)
blue_orange <- c("Snow leopard" = "#0072B2",
                 "Himalayan brown bear" = "#E69F00")
save_fig <- function(p, name, w, h) {
  ggsave(file.path("outputs/figures", name), p,
         width = w, height = h, dpi = 300)
}

# Fig. 1: records generalised to 1-degree cells
gen <- do.call(rbind, lapply(names(species), \(s) {
  o <- models[[s]]$occ
  data.frame(species = species[[s]],
             lon = floor(o$longitude) + 0.5,
             lat = floor(o$latitude) + 0.5)
})) |> count(species, lon, lat)
gen$species <- factor(gen$species, levels = species)
f1 <- ggplot() + border +
  geom_tile(data = gen, aes(lon, lat, fill = n),
            width = 1, height = 1, alpha = 0.85) +
  facet_wrap(~species) +
  scale_fill_viridis_c("Records per 1° cell",
                       option = "cividis") +
  frame + labs(x = NULL, y = NULL)
save_fig(f1, "fig1_records_generalised.png", 8, 3.6)

# Fig. 2: continuous suitability
f2 <- ggplot() + geom_spatraster(data = suit) + border +
  facet_wrap(~lyr, labeller = as_labeller(species)) +
  scale_fill_viridis_c("Suitability (cloglog)",
                       na.value = NA, limits = c(0, 1)) +
  frame + labs(x = NULL, y = NULL)
save_fig(f2, "fig2_suitability.png", 8, 3.6)

# Fig. 3: overlap of the suitable areas
cls <- as.factor(bin[[1]] + 2 * bin[[2]])
levels(cls) <- data.frame(
  id = 0:3,
  class = c("Neither", "Snow leopard only",
            "Brown bear only", "Both"))
f3 <- ggplot() + geom_spatraster(data = cls) + border +
  scale_fill_manual(
    "Suitable habitat", na.value = NA, na.translate = FALSE,
    values = c("Neither" = "grey92",
               "Snow leopard only" = "#0072B2",
               "Brown bear only" = "#E69F00",
               "Both" = "#000000")) +
  frame + labs(x = NULL, y = NULL)
save_fig(f3, "fig3_overlap.png", 6, 4.2)

# Fig. 4: response curves; one predictor varies, the others
# stay at their median over the study area
med <- apply(values(env, na.rm = TRUE), 2, median)
lab <- c(bio1 = "Annual mean temperature (°C)",
         bio12 = "Annual precipitation (mm)",
         bio15 = "Precipitation seasonality (CV)")
curve_one <- function(s, v) {
  rng <- minmax(env[[v]])
  x <- seq(rng[1, 1], rng[2, 1], length.out = 100)
  nd <- as.data.frame(t(replicate(100, med)))
  nd[[v]] <- x
  y <- predict(models[[s]]$model, nd, type = "cloglog")
  data.frame(species = species[[s]], variable = lab[[v]],
             x = x, y = as.numeric(y))
}
rc <- do.call(rbind, lapply(names(species), \(s) {
  do.call(rbind, lapply(names(env), \(v) curve_one(s, v)))
}))
rc$species <- factor(rc$species, levels = species)
f4 <- ggplot(rc, aes(x, y, colour = species)) +
  geom_line(linewidth = 0.9) +
  facet_wrap(~variable, scales = "free_x") +
  scale_colour_manual(NULL, values = blue_orange) +
  labs(x = NULL, y = "Predicted suitability")
save_fig(f4, "fig4_response_curves.png", 8, 3.2)
