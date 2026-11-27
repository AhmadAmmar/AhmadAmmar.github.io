# 01_occurrences.R -- species records from GBIF: download, clean, thin.
# Study area: Hindu Kush, Karakoram and western Himalaya, 66-82 E, 30-38.5 N.
# Species: snow leopard (Panthera uncia) and brown bear (Ursus arctos; in this area the Himalayan
# subspecies U. a. isabellinus).
# Outputs: data/raw/gbif_<species>.csv (as downloaded), data/work/occ_<species>_clean.csv (cleaned, thinned).

library(rgbif)              # GBIF API client
library(CoordinateCleaner)  # flags common georeferencing errors
library(dplyr)
library(terra)

bbox    <- c(xmin = 66, xmax = 82, ymin = 30, ymax = 38.5)
species <- c(snow_leopard = "Panthera uncia", brown_bear = "Ursus arctos")
dir.create("data/raw", recursive = TRUE, showWarnings = FALSE)
dir.create("data/work", recursive = TRUE, showWarnings = FALSE)

# 1. Download ------------------------------------------------------------------
get_gbif <- function(name) {
  key <- name_backbone(name)$usageKey
  res <- occ_search(taxonKey = key, hasCoordinate = TRUE, hasGeospatialIssue = FALSE,
                    decimalLongitude = paste(bbox["xmin"], bbox["xmax"], sep = ","),
                    decimalLatitude  = paste(bbox["ymin"], bbox["ymax"], sep = ","),
                    limit = 5000)
  res$data
}

raw <- lapply(species, get_gbif)
for (s in names(raw)) {
  keep <- intersect(c("key", "scientificName", "decimalLongitude", "decimalLatitude", "year", "basisOfRecord",
                      "coordinateUncertaintyInMeters", "countryCode", "datasetName", "institutionCode"), names(raw[[s]]))
  write.csv(raw[[s]][, keep], file.path("data/raw", paste0("gbif_", s, ".csv")), row.names = FALSE)
}

# 2. Clean ---------------------------------------------------------------------
clean_one <- function(d) {
  n0 <- nrow(d)
  d <- d |>
    filter(!is.na(decimalLongitude), !is.na(decimalLatitude)) |>
    filter(is.na(year) | year >= 1990) |>                                  # recent records only
    filter(is.na(coordinateUncertaintyInMeters) | coordinateUncertaintyInMeters <= 30000) |>  # iNaturalist obscures threatened species by ~29 km
    filter(basisOfRecord %in% c("HUMAN_OBSERVATION", "MACHINE_OBSERVATION", "OCCURRENCE", "OBSERVATION",
                                "PRESERVED_SPECIMEN", "MATERIAL_SAMPLE"))
  n1 <- nrow(d)
  flags <- clean_coordinates(d, lon = "decimalLongitude", lat = "decimalLatitude", species = "scientificName",
                             countries = NULL, tests = c("capitals", "centroids", "equal", "institutions",
                                                         "zeros", "duplicates"), value = "flagged", verbose = FALSE)
  d <- d[flags, ]
  list(data = d, steps = c(downloaded = n0, after_filters = n1, after_cleaner = nrow(d)))
}

# 3. Thin: keep one record per 20 km grid cell (coarser than the 30 km uncertainty would be pointless) ---
thin_grid <- function(d, km = 20) {
  r <- rast(ext(bbox), res = km / 111, crs = "EPSG:4326")     # about km kilometres at these latitudes
  cell <- cellFromXY(r, as.matrix(d[, c("decimalLongitude", "decimalLatitude")]))
  d[!duplicated(cell), ]
}

summary_rows <- list()
for (s in names(raw)) {
  cl <- clean_one(raw[[s]])
  th <- thin_grid(cl$data)
  write.csv(th, file.path("data/work", paste0("occ_", s, "_clean.csv")), row.names = FALSE)
  summary_rows[[s]] <- data.frame(species = s, t(cl$steps), after_thinning = nrow(th))
}
tab <- do.call(rbind, summary_rows)
dir.create("outputs/tables", recursive = TRUE, showWarnings = FALSE)
write.csv(tab, "outputs/tables/occurrence_cleaning.csv", row.names = FALSE)
print(tab)
