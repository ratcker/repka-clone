import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";

function EmptyPage(){
    return(
        <>
        <SiteHeader user={null} />
        <main></main>
        </>
    )
}

export default EmptyPage;