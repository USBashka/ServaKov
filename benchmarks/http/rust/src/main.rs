use axum::serve::ListenerExt;
use axum::{Json, Router, extract::Query, http::StatusCode, routing::get};
use serde::{Deserialize, Serialize};
use std::fs::{self, File, OpenOptions};
use std::io::{self, Write};
use std::os::unix::fs::OpenOptionsExt;
use tower_http::services::ServeDir;

#[derive(Deserialize)]
struct Photo {
    id: u16,
}

#[derive(Serialize)]
struct Counter {
    views: u64,
}

// Match the demo's lock, atomic replacement and two durability barriers.
// All paths are relative to the temporary copy of dist/.
fn count(id: u16, increment: bool) -> io::Result<Counter> {
    let path = format!("data/views/{id}.txt");
    let lock = OpenOptions::new()
        .create(true).append(true).mode(0o600).open(format!("{path}.lock"))?;
    lock.lock()?;
    let mut views = match fs::read_to_string(&path) {
        Ok(s) => s.parse::<u64>().map_err(io::Error::other)?,
        Err(e) if e.kind() == io::ErrorKind::NotFound => 0,
        Err(e) => return Err(e),
    };
    if increment {
        views += 1;
        let draft = format!("{path}.tmp");
        let mut file = OpenOptions::new()
            .write(true).create_new(true).mode(0o600).open(&draft)?;
        write!(file, "{views}")?;
        file.sync_all()?;
        fs::rename(draft, path)?;
        File::open("data/views")?.sync_all()?;
    }
    Ok(Counter { views })
}

async fn counter(Query(photo): Query<Photo>, method: axum::http::Method)
    -> Result<Json<Counter>, StatusCode>
{
    if photo.id > 999 {
        return Err(StatusCode::BAD_REQUEST);
    }
    tokio::task::spawn_blocking(move || count(photo.id, method == axum::http::Method::POST))
        .await.map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?
        .map(Json).map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let port: u16 = std::env::args().nth(1).unwrap().parse().unwrap();
    let app = Router::new()
        .route("/api/views", get(counter).post(counter))
        .fallback_service(ServeDir::new("public").append_index_html_on_directories(true));
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", port)).await.unwrap();
    let listener = listener.tap_io(|tcp| tcp.set_nodelay(true).unwrap());
    axum::serve(listener, app).await.unwrap();
}
