// Suspicious Encoded Scripts in a WMI Consumer (18aa5578-4930-e3f7-01d6-49277db69f4f)
#[path = "../log_consumer.rs"]
mod log_consumer;
fn main() {
    log_consumer::run(
        "wmi_log_encoded",
        "VGhpcyBwcm9ncmFtIGNhbm5vdCBiZSBydW4gaW4gRE9TIG1vZGU=",
    )
}
