use axum::{routing::{get, post}, Router};
use std::net::SocketAddr;
use tower::ServiceBuilder;
use tower_http::{limit::RequestBodyLimitLayer, trace::TraceLayer};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};

mod api;
mod config;
mod errors;
mod flatten;
mod json_to_csv;
mod json_to_parquet;
mod storage;

use config::Config;
use utoipa::OpenApi;
use utoipa_swagger_ui::SwaggerUi;

#[derive(OpenApi)]
#[openapi(
    paths(
        api::health_check,
        api::convert_json_to_csv_endpoint,
        api::convert_json_to_parquet_endpoint,
    ),
    components(
        schemas(api::ConversionResponse, api::ErrorResponse)
    ),
    tags(
        (name = "conversion", description = "High-performance file conversion API")
    )
)]
struct ApiDoc;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    dotenvy::dotenv().ok();
    
    tracing_subscriber::registry()
        .with(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "info,json_to_csv_service=debug".into()),
        )
        .with(tracing_subscriber::fmt::layer())
        .init();

    let config = Config::from_env()?;
    tracing::info!("Configuration loaded: {:?}", config);

    std::fs::create_dir_all(&config.output_dir)?;
    tracing::info!("Output directory: {}", config.output_dir);

    let state = api::AppState::new(config.clone());
    let max_body_size = (config.max_file_size_mb * 1024 * 1024) as usize;

    let app = Router::new()
        .route("/health", get(api::health_check))
        .route("/convert/json-to-csv", post(api::convert_json_to_csv_endpoint))
        .route("/convert/json-to-parquet", post(api::convert_json_to_parquet_endpoint))
        .merge(SwaggerUi::new("/swagger-ui").url("/api-docs/openapi.json", ApiDoc::openapi()))
        .layer(
            ServiceBuilder::new()
                .layer(TraceLayer::new_for_http())
                .layer(RequestBodyLimitLayer::new(max_body_size))
        )
        .with_state(state);

    let addr = SocketAddr::from(([0, 0, 0, 0], config.port));
    tracing::info!("Server listening on http://{}", addr);
    tracing::info!("Swagger UI available at http://{}/swagger-ui", addr);
    
    let listener = tokio::net::TcpListener::bind(addr).await?;
    axum::serve(listener, app).await?;

    Ok(())
}
