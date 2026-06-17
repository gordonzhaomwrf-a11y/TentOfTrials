// Tally: 2 deprecated public functions

#[deprecated(note = "Use v2::stream instead")]
pub fn migrate() {
    // existing implementation
}

#[deprecated(note = "Use v2::stream instead")]
pub fn rollback() {
    // existing implementation
}

pub fn new_migrate() {
    // this function is not deprecated
}
