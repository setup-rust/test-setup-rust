fn main() {
    cc::Build::new().file("native/sum.c").compile("native_sum");
    println!("cargo:rerun-if-changed=native/sum.c");
}
