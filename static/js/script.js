function changeYear() {

    let course = document.getElementById("course").value;
    let year = document.getElementById("year");

    year.innerHTML = "";

    if(course === "UG"){
        year.innerHTML = `
            <option>I</option>
            <option>II</option>
            <option>III</option>
        `;
    }

    else if(course === "PG"){
        year.innerHTML = `
            <option>I</option>
            <option>II</option>
        `;
    }

    else{
        year.innerHTML = `<option>Select Year</option>`;
    }

}