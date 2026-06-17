// Tally: 2 deprecated public functions

#[deprecated(note = "Use v2::stream instead")]
pub fn foo() {
    // existing implementation
}

#[deprecated(note = "Use v2::stream instead")]
pub fn bar() {
    // existing implementation
}

pub fn still_valid() {
    // this function is not deprecated
}
