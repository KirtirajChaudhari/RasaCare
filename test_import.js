
try {
    const supabase = require('@supabase/supabase-js');
    console.log('Supabase package found:', !!supabase);
    console.log('CreateClient exists:', !!supabase.createClient);
} catch (error) {
    console.error('Error requiring supabase:', error);
}
