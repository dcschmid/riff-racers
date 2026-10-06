fn main() {
    println!("cargo:rerun-if-env-changed=RR_LAUNCHER_CONFIG");
    let config = std::env::var("RR_LAUNCHER_CONFIG")
        .map(|p| {
            println!("cargo:rerun-if-changed={p}");
            std::fs::read_to_string(p).expect("launcher configuration")
        })
        .unwrap_or_else(|_| "{\"offline\":true,\"base_url\":\"\",\"keys\":{}}".into());
    println!(
        "cargo:rustc-env=RR_EMBEDDED_CONFIG={}",
        config.replace('\n', "")
    );
    println!("cargo:rerun-if-changed=ui/launcher.slint");
    #[cfg(feature = "ui")]
    {
        slint_build::compile("ui/launcher.slint").expect("launcher UI");
    }
}
