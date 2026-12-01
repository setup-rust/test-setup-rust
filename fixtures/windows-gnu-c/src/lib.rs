#[cfg(test)]
mod tests {
    extern "C" {
        fn native_sum(left: i32, right: i32) -> i32;
    }

    #[test]
    fn calls_the_c_library() {
        assert_eq!(unsafe { native_sum(19, 23) }, 42);
    }
}
